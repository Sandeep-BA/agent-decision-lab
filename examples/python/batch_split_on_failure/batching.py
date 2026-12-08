"""Batched model calls: id matching, error-aware splitting and grouping by customer.

Author: Sandeep Belgavi. Synthetic and offline. `FakeModel` stands in for a model provider with two
deterministic faults taken from the companion lab: a poison case makes any call containing it fail
with a content error, and CASE-5107 is left out of the reply whenever it shares a call with other
cases. Token figures are fixture constants (800 per call plus 160 per case), not measurements.
"""
from __future__ import annotations

CUSTOMERS = ["Jenya", "Tanishka", "Geetha", "Dinky", "Hansini"]
LABELS = ["wrong edition", "damaged", "late", "duplicate gift"]
CASES = [{"id": f"CASE-{5101 + i}", "customer": CUSTOMERS[i % 5], "label": LABELS[i % 4]} for i in range(16)]
OVERHEAD, PER_CASE = 800, 160


class ContentError(Exception):
    """The reply was unusable because of what a case contains."""


class FakeModel:
    def __init__(self, poison=("CASE-5111",), drops_when_shared=("CASE-5107",)):
        self.poison, self.drops = set(poison), set(drops_when_shared)
        self.calls = self.tokens = self.exposures = 0
        self.log: list[list[str]] = []

    def __call__(self, batch: list[dict]) -> list[dict]:
        self.calls += 1
        self.tokens += OVERHEAD + PER_CASE * len(batch)
        self.exposures += sum(1 for a in batch for b in batch if a["customer"] != b["customer"])
        self.log.append([c["id"] for c in batch])
        if any(c["id"] in self.poison for c in batch):
            raise ContentError("reply cannot be parsed")
        return [{"case_id": c["id"], "label": c["label"]} for c in batch
                if not (len(batch) > 1 and c["id"] in self.drops)]


def match_answers(batch: list[dict], reply: list[dict]) -> tuple[dict, list[str]]:
    expected = {case["id"] for case in batch}
    answers, extra = {}, []
    for item in reply:
        cid = item.get("case_id")
        if cid in expected and cid not in answers:
            answers[cid] = item["label"]
        else:
            extra.append(cid)            # unknown, duplicate or missing id
    missing = sorted(expected - answers.keys())
    if extra:
        raise ValueError(f"reply has ids that were not asked for: {extra}")
    return answers, missing                # resend each missing case alone


def run(batch, call_model, review_queue, max_depth=6, split="bisect"):
    """Id-matched batch call; content failures are split ('bisect' or 'per_item')."""
    if max_depth < 0:                      # a case dropped even when alone
        review_queue.extend(case["id"] for case in batch)
        return {}
    try:
        reply = call_model(batch)
    except ContentError:
        if len(batch) == 1:
            review_queue.append(batch[0]["id"])
            return {}
        parts = [batch[: (len(batch) + 1) // 2], batch[(len(batch) + 1) // 2:]] if split == "bisect" \
            else [[c] for c in batch]
        out = {}
        for part in parts:
            out.update(run(part, call_model, review_queue, max_depth - 1, split))
        return out
    answers, missing = match_answers(batch, reply)
    for case in batch:
        if case["id"] in missing:
            answers.update(run([case], call_model, review_queue, max_depth - 1, split))
    return answers


def run_by_position(batch, call_model, max_retries=1):
    """The naive design: retry the whole call, then map answers by position. Returns (answers, lost)."""
    for _ in range(max_retries + 1):
        try:
            reply = call_model(batch)
        except ContentError:
            continue
        return {case["id"]: item["label"] for case, item in zip(batch, reply)}, []
    return {}, [c["id"] for c in batch]


def batches_of(cases, size, per_customer=False):
    if not per_customer:
        return [cases[i:i + size] for i in range(0, len(cases), size)]
    out = []
    for name in CUSTOMERS:
        own = [c for c in cases if c["customer"] == name]
        out += [own[i:i + size] for i in range(0, len(own), size)]
    return out


def evaluate(design: str, size: int = 8, per_customer: bool = False, poison=("CASE-5111",)) -> dict:
    model, review, answers = FakeModel(poison=poison), [], {}
    truth = {c["id"]: c["label"] for c in CASES}
    # A position-mapped answer is "correct" only if it is the label of the case it was assigned to
    # AND came from that case; labels repeat, so track the source id instead of comparing labels.
    misattributed = 0
    for batch in batches_of(CASES, size, per_customer):
        if design == "retry_whole_by_position":
            got, _ = run_by_position(batch, _with_source(model))
            for cid, (src, label) in got.items():
                if src == cid:
                    answers[cid] = label
                else:
                    misattributed += 1
        else:
            answers.update(run(batch, model, review, split=design))
    correct = sum(1 for cid, label in answers.items() if truth[cid] == label)
    poisoned = set(poison)
    lost = [c["id"] for c in CASES if c["id"] not in answers and c["id"] not in poisoned]
    return {"design": design, "batch_size": size, "per_customer": per_customer, "calls": model.calls,
            "tokens": model.tokens, "correct": correct, "misattributed": misattributed,
            "healthy_lost": len(lost) - misattributed, "review_queue": review,
            "cross_customer_exposures": model.exposures}


def _with_source(model):
    def call(batch):
        reply = model(batch)
        return [{"case_id": r["case_id"], "label": (r["case_id"], r["label"])} for r in reply]
    return call
