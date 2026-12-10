"""Schema compatibility (Avro resolution rules, simplified) plus semantic contract checks for one event.

Author: Sandeep Belgavi. Synthetic Belgavi's Book Store event; no registry or broker is contacted.
A schema here is {"fields": {name: {"type": ..., "default": ... (optional), "symbols": [...] (enums)}}}.
"""
from __future__ import annotations

import copy

V1 = {"name": "ReturnApproved", "fields": {
    "case_id": {"type": "string"},
    "amount": {"type": "int"},                     # rupees, per the contract below
    "reason_code": {"type": "enum", "symbols": ["damaged", "wrong_item", "changed_mind"]},
    "notes": {"type": "string", "default": ""},
}}

CONTRACT = {
    "amount": {"unit": "INR", "min": 1, "max_field": "order_total"},
    "reason_code": {"allowed": ["damaged", "wrong_item", "changed_mind"]},
    "required_context": ["case_id", "amount", "reason_code"],
}


def can_read(reader: dict, writer: dict) -> list[str]:
    """Problems when `reader` decodes data written with `writer` (Avro schema resolution, no aliases)."""
    problems = []
    for name, rf in reader["fields"].items():
        wf = writer["fields"].get(name)
        if wf is None:
            if "default" not in rf:
                problems.append(f"reader field {name} is missing from the writer and has no default")
            continue
        if rf["type"] != wf["type"]:
            problems.append(f"field {name} changes type {wf['type']} -> {rf['type']}")
        elif rf["type"] == "enum":
            unknown = set(wf["symbols"]) - set(rf["symbols"])
            if unknown and "default" not in rf:
                problems.append(f"reader enum {name} lacks symbols {sorted(unknown)} and has no enum default")
    return problems


def compatible(new: dict, old: dict, mode: str) -> list[str]:
    checks = {"NONE": [], "BACKWARD": [(new, old)], "FORWARD": [(old, new)], "FULL": [(new, old), (old, new)]}[mode]
    return [p for reader, writer in checks for p in can_read(reader, writer)]


def semantic_problems(sample: dict, order_total: int, contract: dict = CONTRACT) -> list[str]:
    out = []
    for f in contract["required_context"]:
        if f not in sample:
            out.append(f"required context field {f} is missing")
    a = sample.get("amount")
    if a is not None and not (contract["amount"]["min"] <= a <= order_total):
        out.append(f"amount {a} is outside 1..{order_total} INR (the order total)")
    rc = sample.get("reason_code")
    if rc is not None and rc not in contract["reason_code"]["allowed"]:
        out.append(f"reason_code {rc} is not in the agreed list")
    return out


def change(kind: str) -> tuple[dict, dict]:
    """Return (v2 schema, sample v2 event for CASE-7310, refund 450 rupees on a 600 rupee order)."""
    v2 = copy.deepcopy(V1)
    sample = {"case_id": "CASE-7310", "amount": 450, "reason_code": "damaged", "notes": "spine torn"}
    f = v2["fields"]
    if kind == "add_optional":
        f["restocking_fee"] = {"type": "int", "default": 0}; sample["restocking_fee"] = 0
    elif kind == "add_required":
        f["restocking_fee"] = {"type": "int"}; sample["restocking_fee"] = 0
    elif kind == "remove_optional":
        del f["notes"]; del sample["notes"]
    elif kind == "remove_required":
        del f["reason_code"]; del sample["reason_code"]
    elif kind == "rename":
        f["refund_amount"] = f.pop("amount"); sample["refund_amount"] = sample.pop("amount")
    elif kind == "unit_change":
        sample["amount"] = 45000                  # paise; the schema still says int
    elif kind == "enum_add":
        f["reason_code"]["symbols"].append("damaged_in_transit"); sample["reason_code"] = "damaged_in_transit"
    else:
        raise ValueError(kind)
    return v2, sample


KINDS = ["add_optional", "add_required", "remove_optional", "remove_required", "rename", "unit_change", "enum_add"]

if __name__ == "__main__":
    import json
    rows = []
    for k in KINDS:
        v2, sample = change(k)
        rows.append({"change": k, **{m: ("accept" if not compatible(v2, V1, m) else "reject") for m in
                                     ["BACKWARD", "FORWARD", "FULL"]},
                     "semantic_problems": semantic_problems(sample, 600)})
    print(json.dumps(rows, indent=2))
