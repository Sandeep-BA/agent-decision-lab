"""Replay recorded logical-decoding events against five CDC consumer rules. Author: Sandeep Belgavi.

recorded/test_decoding_pg18.txt is the output of probe_pg.py on PostgreSQL 18.4 (long values are
abbreviated by the probe). The table is a synthetic Belgavi's Book Store help-desk case.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

UNCHANGED = object()
PLACEHOLDER = "__debezium_unavailable_value"
FIELD = re.compile(r"(\w+)\[[^\]]+\]:(unchanged-toast-datum|'(?:[^']|'')*'|\S+)")


def _value(raw: str):
    if raw == "unchanged-toast-datum":
        return UNCHANGED
    if raw.startswith("'"):
        return raw[1:-1].replace("''", "'")
    return raw


def parse_event(line: str) -> dict:
    """Parse one test_decoding UPDATE line into {'new': {...}, 'old': {...} or None}."""
    body = line.split("UPDATE:", 1)[1]
    old = None
    if "old-key:" in body:
        old_part, new_part = body.split("new-tuple:", 1)
        old = {k: _value(v) for k, v in FIELD.findall(old_part.split("old-key:", 1)[1])}
    else:
        new_part = body
    return {"new": {k: _value(v) for k, v in FIELD.findall(new_part)}, "old": old}


def load(identity: str) -> list[dict]:
    text = (Path(__file__).parent / "recorded" / "test_decoding_pg18.txt").read_text(encoding="utf-8")
    section = text.split(f"== replica identity {identity};", 1)[1].split("==", 1)[0]
    return [parse_event(l) for l in section.splitlines() if "UPDATE:" in l]


# The row as inserted, before the slot existed. A consumer that started from a snapshot has it.
INITIAL = {"id": "1", "status": "open", "notes": "4358b500...(12000 chars)", "attachment": '{"scan": "53aefec0...(long)"}'}
SOURCE_FINAL = {"id": "1", "status": "closed", "notes": "d4bc6d5c...(12000 chars)", "attachment": '{"scan": "53aefec0...(long)"}'}


def apply(rule: str, target: dict, event: dict, source_now: dict) -> list[str]:
    """Apply one event to the target row in place; return the columns that could not be filled."""
    missing = []
    for col, value in event["new"].items():
        if value is not UNCHANGED:
            target[col] = value
        elif rule == "overwrite_null":
            target[col] = None
        elif rule == "placeholder":
            target[col] = PLACEHOLDER
        elif rule == "keep_previous":
            if col not in target:
                missing.append(col)
        elif rule == "from_old_tuple":
            if event["old"] is not None and event["old"].get(col) is not UNCHANGED:
                target[col] = event["old"][col]
            else:
                missing.append(col)
                target.pop(col, None)
        elif rule == "refetch":
            target[col] = source_now[col]  # read from the source later: may be newer than this event
        else:
            raise ValueError(rule)
    return missing


def replay(identity: str, rule: str, snapshot: bool) -> dict:
    target = dict(INITIAL) if snapshot else {}
    missing = []
    for event in load(identity):
        missing += apply(rule, target, event, SOURCE_FINAL)
    wrong = sorted(c for c in SOURCE_FINAL if target.get(c) != SOURCE_FINAL[c])
    return {"identity": identity, "rule": rule, "snapshot": snapshot, "unfilled_markers": len(missing),
            "wrong_columns": wrong, "correct": not wrong}


RULES = ("overwrite_null", "placeholder", "keep_previous", "from_old_tuple", "refetch")


def demo() -> list[dict]:
    return [replay(i, r, s) for i in ("default", "full") for r in RULES for s in (True, False)]


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
