"""Aggregator for parallel lookups behind one help-desk answer. Author: Sandeep Belgavi.

Synthetic fixture: CASE-7301 fans out to six lookups with fixed arrival times in
milliseconds. The aggregator decides when to reply (completion rule, deadline,
early stop), how to resolve two delivery trackers that disagree, and what to do
with results that arrive after the first reply. It mirrors the interactive lab.
"""
from dataclasses import dataclass

REQUIRED = ("orders", "payments", "fraud")


@dataclass(frozen=True)
class Config:
    rule: str = "required"          # required | all
    deadline_ms: int = 1000
    returns_ms: int = 2600
    fraud: str = "clear"            # clear | hold
    early_stop: bool = True
    conflict: str = "latest"        # primary | latest | quorum
    late: str = "amend"             # amend | discard
    tracker_b_agrees: bool = False


def sources(cfg):
    b_agree = cfg.tracker_b_agrees
    items = [
        {"id": "orders", "ms": 120, "field": "order", "value": "shipped"},
        {"id": "payments", "ms": 300, "field": "payment", "value": "paid"},
        {"id": "trackerB", "ms": 400, "field": "delivery", "value": "delivered" if b_agree else "in_transit", "event_at": "10:42" if b_agree else "09:15"},
        {"id": "trackerA", "ms": 900, "field": "delivery", "value": "delivered", "event_at": "10:42"},
        {"id": "fraud", "ms": 1500, "field": "fraud", "value": cfg.fraud},
        {"id": "returns", "ms": cfg.returns_ms, "field": "refund", "value": "eligible"},
    ]
    return sorted(items, key=lambda s: (s["ms"], s["id"]))


def _validate(cfg):
    if cfg.rule not in ("required", "all") or cfg.conflict not in ("primary", "latest", "quorum") or cfg.late not in ("amend", "discard") or cfg.fraud not in ("clear", "hold"):
        raise ValueError("unknown option")
    if not (100 <= cfg.deadline_ms <= 5000 and 100 <= cfg.returns_ms <= 6000):
        raise ValueError("time out of range")


def delivery(cfg, arrived):
    trackers = [s for s in arrived if s["field"] == "delivery"]
    if not trackers:
        return "unknown", "no tracker answered"
    values = {s["value"] for s in trackers}
    if len(values) == 1:
        return values.pop(), f"{len(trackers)} tracker(s) agree"
    if cfg.conflict == "primary":
        return next(s["value"] for s in trackers if s["id"] == "trackerB"), "primary tracker B wins the conflict"
    if cfg.conflict == "latest":
        newest = max(trackers, key=lambda s: s["event_at"])
        return newest["value"], f"newest carrier event ({newest['event_at']}) wins"
    return "unknown", "no two trackers agree, so quorum fails"


def decide(cfg, arrived, all_ids):
    got = {s["id"]: s for s in arrived}
    status, why = delivery(cfg, arrived)
    if "fraud" in got and got["fraud"]["value"] == "hold":
        decision = "hold_for_review"
    elif any(r not in got for r in REQUIRED):
        decision = "reply_pending"
    elif status == "unknown":
        decision = "ask_a_person"
    else:
        decision = "answer_customer"
    return {"decision": decision, "delivery": status, "delivery_why": why,
            "refund": "eligible" if "returns" in got else "not yet known",
            "missing": [i for i in all_ids if i not in got]}


def simulate(cfg=Config()):
    _validate(cfg)
    items = sources(cfg)
    ids = [s["id"] for s in items]
    arrived, versions, trace = [], [], []
    completed_at, late, discarded, terminal = None, 0, 0, False

    def done():
        if cfg.early_stop and any(s["id"] == "fraud" and s["value"] == "hold" for s in arrived):
            return "fraud hold stops the wait"
        if cfg.rule == "all" and len(arrived) == len(items):
            return "every lookup answered"
        if cfg.rule == "required" and all(r in {s["id"] for s in arrived} for r in REQUIRED):
            return "required lookups answered"
        return None

    def emit(t, why):
        nonlocal terminal
        v = {"version": len(versions) + 1, "time_ms": t, "why": why, **decide(cfg, arrived, ids)}
        versions.append(v)
        trace.append((t, "sent" if v["version"] == 1 else "amended", f"v{v['version']} {v['decision']} delivery={v['delivery']} refund={v['refund']}"))
        terminal = terminal or v["decision"] == "hold_for_review"

    for s in items:
        if completed_at is None and s["ms"] > cfg.deadline_ms:
            completed_at = cfg.deadline_ms
            trace.append((cfg.deadline_ms, "deadline", f"{len(arrived)} of {len(items)} lookups in"))
            emit(cfg.deadline_ms, "deadline")
        arrived.append(s)
        if completed_at is None:
            trace.append((s["ms"], "arrived", f"{s['id']}={s['value']}"))
            why = done()
            if why:
                completed_at = s["ms"]
                emit(s["ms"], why)
            continue
        late += 1
        if terminal or cfg.late == "discard":
            discarded += 1
            trace.append((s["ms"], "late_dropped", f"{s['id']}={s['value']}"))
        elif decide(cfg, arrived[:-1], ids) != decide(cfg, arrived, ids):
            emit(s["ms"], "late result changed the answer")
        else:
            trace.append((s["ms"], "late_no_change", s["id"]))
    if completed_at is None:
        completed_at = cfg.deadline_ms
        emit(cfg.deadline_ms, "deadline")
    first, final = versions[0], versions[-1]
    wrong = sum(1 for v in versions if v["decision"] == "answer_customer" and v["delivery"] != "delivered")
    if final["decision"] == "hold_for_review":
        outcome = "held_for_review"
    elif wrong:
        outcome = "customer_told_wrong_status"
    elif final["decision"] == "answer_customer":
        outcome = "complete_answer" if final["refund"] == "eligible" else "answer_without_refund"
    else:
        outcome = final["decision"]
    return {"outcome": outcome, "completed_at_ms": completed_at, "first_decision": first["decision"],
            "final_decision": final["decision"], "versions_sent": len(versions), "late_arrivals": late,
            "discarded_late": discarded, "wrong_status_replies": wrong, "final_delivery": final["delivery"],
            "final_refund": final["refund"], "missing_at_first": first["missing"], "versions": versions, "trace": trace}
