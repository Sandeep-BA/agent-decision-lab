"""Approval tests for artifacts an agent system renders. Author: Sandeep Belgavi.

Five synthetic Belgavi's Book Store cases with recorded model decisions. No model is called: the
decisions are replayed from RECORDINGS, which is how an approval test stays offline and repeatable.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

CASES = [
    {"case_id": "CASE-6301", "customer": "Jenya", "title": "A Field Guide to Ferns", "paid": 18.50},
    {"case_id": "CASE-6302", "customer": "Tanishka", "title": "Paper Boats", "paid": 9.00},
    {"case_id": "CASE-6303", "customer": "Geetha", "title": "The Quiet Garden", "paid": 24.00},
    {"case_id": "CASE-6304", "customer": "Dinky", "title": "Stars for Beginners", "paid": 15.75},
    {"case_id": "CASE-6305", "customer": "Hansini", "title": "Rivers of Ink", "paid": 31.20},
]

RECORDING_V1 = {
    "CASE-6301": {"action": "refund", "amount": 18.50, "reason_code": "damaged", "agent_note": "Torn dust jacket, photo attached."},
    "CASE-6302": {"action": "refund", "amount": 9.00, "reason_code": "wrong_edition", "agent_note": "Paperback ordered, hardback sent."},
    "CASE-6303": {"action": "replacement", "amount": 0.00, "reason_code": "damaged", "agent_note": "Water damage on arrival."},
    "CASE-6304": {"action": "refund", "amount": 15.75, "reason_code": "late", "agent_note": "Arrived after the gift date."},
    "CASE-6305": {"action": "refund", "amount": 31.20, "reason_code": "duplicate", "agent_note": "Ordered twice by mistake."},
}

# A new prompt: three notes are reworded and CASE-6304 now gets a replacement instead of a refund.
RECORDING_V2 = json.loads(json.dumps(RECORDING_V1))
RECORDING_V2["CASE-6301"]["agent_note"] = "Dust jacket torn; customer sent a photo."
RECORDING_V2["CASE-6302"]["agent_note"] = "Customer ordered the paperback and received the hardback."
RECORDING_V2["CASE-6305"]["agent_note"] = "Duplicate order placed by mistake."
RECORDING_V2["CASE-6304"].update({"action": "replacement", "amount": 0.00})

TEMPLATE_V1 = ("Hello {customer},\n\nAbout your return of \"{title}\" ({case_id}):\n{action_line}\n\n"
               "Sent {sent_at} - message {message_id}\nBelgavi's Book Store\n")
TEMPLATE_V2 = ("Hello {customer},\n\nAbout your return of \"{title}\" ({case_id}):\n{action_line}\n"
               "Your prepaid return label is attached.\n\nSent {sent_at} - message {message_id}\nBelgavi's Book Store\n")


def action_line(d: dict) -> str:
    if d["action"] == "refund":
        return f"We have refunded {d['amount']:.2f} to your original payment method."
    return "We will send you a replacement copy."


def render(case: dict, decision: dict, sent_at: str, message_id: str, template: str) -> tuple[str, dict]:
    """Pure renderer: time and ids come in as arguments, never from a clock or random source."""
    email = template.format(customer=case["customer"], title=case["title"], case_id=case["case_id"],
                            action_line=action_line(decision), sent_at=sent_at, message_id=message_id)
    record = {"case_id": case["case_id"], "customer": case["customer"], "action": decision["action"],
              "amount": decision["amount"], "reason_code": decision["reason_code"],
              "agent_note": decision["agent_note"], "closed_at": sent_at, "message_id": message_id}
    return email, record


SCRUBBERS = [
    (re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z"), "<timestamp>"),
    (re.compile(r"MSG-[0-9a-f]{12}"), "<message-id>"),
]
DECISION_FIELDS = ("case_id", "action", "amount", "reason_code")


def scrub_text(text: str) -> str:
    for pattern, placeholder in SCRUBBERS:
        text = pattern.sub(placeholder, text)
    return text


def scrub_record(record: dict, prose_fields=("agent_note",)) -> str:
    stable = {k: ("<prose>" if k in prose_fields else v) for k, v in record.items()}
    return scrub_text(json.dumps(stable, indent=2, sort_keys=True))


def artifact_text(email: str, record: dict, scrub: bool) -> str:
    if scrub:
        return scrub_text(email) + "\n---\n" + scrub_record(record)
    return email + "\n---\n" + json.dumps(record, indent=2, sort_keys=True)


def classify(approved: dict, received: dict, approved_text: str, received_text: str) -> str:
    if any(approved[f] != received[f] for f in DECISION_FIELDS):
        return "decision_change"
    if approved_text != received_text:
        return "presentation_change"
    return "unchanged"


def run(recording: dict, template: str, run_no: int) -> dict[str, tuple[str, dict]]:
    """Each run has its own clock and message ids, like two real executions."""
    out = {}
    for i, case in enumerate(CASES):
        sent_at = f"2026-12-0{run_no}T10:{i:02d}:00Z"
        message_id = f"MSG-{run_no:04x}{i:08x}"
        out[case["case_id"]] = render(case, recording[case["case_id"]], sent_at, message_id, template)
    return out


def compare(approved_run: dict, received_run: dict, scrub: bool) -> dict:
    counts = {"unchanged": 0, "presentation_change": 0, "decision_change": 0}
    details = []
    for cid, (a_email, a_rec) in approved_run.items():
        r_email, r_rec = received_run[cid]
        kind = classify(a_rec, r_rec, artifact_text(a_email, a_rec, scrub), artifact_text(r_email, r_rec, scrub))
        counts[kind] += 1
        if kind == "decision_change":
            fields = [f for f in DECISION_FIELDS if a_rec[f] != r_rec[f]]
            details.append({"case_id": cid, "fields": fields})
    return {**counts, "decision_changes": details}


def verify(approved_dir: Path, received_run: dict) -> list[str]:
    """File-based approval: write <case>.received.txt next to <case>.approved.txt on mismatch.
    Never copies received over approved; a person does that in a reviewed change."""
    failures = []
    for cid, (email, rec) in received_run.items():
        text = artifact_text(email, rec, scrub=True)
        approved = approved_dir / f"{cid}.approved.txt"
        received = approved_dir / f"{cid}.received.txt"
        if approved.exists() and approved.read_text(encoding="utf-8") == text:
            received.unlink(missing_ok=True)
            continue
        received.write_text(text, encoding="utf-8")
        failures.append(cid)
    return failures


def demo() -> dict:
    baseline = run(RECORDING_V1, TEMPLATE_V1, 1)
    return {
        "same_inputs_no_scrubbers": compare(baseline, run(RECORDING_V1, TEMPLATE_V1, 2), scrub=False),
        "same_inputs_with_scrubbers": compare(baseline, run(RECORDING_V1, TEMPLATE_V1, 2), scrub=True),
        "new_template": compare(baseline, run(RECORDING_V1, TEMPLATE_V2, 2), scrub=True),
        "new_recording": compare(baseline, run(RECORDING_V2, TEMPLATE_V1, 2), scrub=True),
    }


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--write-approved":
        target = Path(sys.argv[2])
        target.mkdir(parents=True, exist_ok=True)
        for cid, (email, rec) in run(RECORDING_V1, TEMPLATE_V1, 1).items():
            (target / f"{cid}.approved.txt").write_text(artifact_text(email, rec, scrub=True), encoding="utf-8")
        print(f"wrote {len(CASES)} approved files to {target}; review them before committing")
    else:
        print(json.dumps(demo(), indent=2))
