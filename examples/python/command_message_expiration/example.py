"""Queued agent commands with a per-command valid-until, compared with no expiry and one broker TTL.

Author: Sandeep Belgavi. Original teaching example. Replays a synthetic three-hour dispatcher outage at
a book store help desk: six commands are decided while the dispatcher is down and executed when it
recovers. Standard library only; no broker, model or service is contacted.
"""
import argparse
import json
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).parent
VALIDITY = {  # set by the business, not by the model
    "send_message": timedelta(hours=2),
    "hold_copy": timedelta(minutes=30),
    "issue_refund": timedelta(hours=24),
    "cancel_order": timedelta(hours=1),
    "status_message": timedelta(hours=4),
    "pickup_notice": timedelta(hours=12),  # always capped by the pickup deadline
}


@dataclass(frozen=True)
class Command:
    command_id: str
    case_id: str
    kind: str
    decided_at: datetime
    valid_until: datetime
    case_version: int


def new_command(command_id, case_id, kind, now, case_version, hard_deadline=None):
    until = now + VALIDITY[kind]
    if hard_deadline is not None:  # an explicit business deadline can only shorten the window
        until = min(until, hard_deadline)
    return Command(command_id, case_id, kind, now, until, case_version)


def check(cmd, now, current_case_version):
    """Run immediately before the side effect. Returns None when the command may execute."""
    if now >= cmd.valid_until:
        return "expired"
    if current_case_version != cmd.case_version:
        return "stale"
    return None


def load_fixture():
    raw = json.loads((HERE / "fixture.json").read_text(encoding="utf-8"))
    day = datetime.fromisoformat(raw["day"])
    at = lambda hhmm: day.replace(hour=int(hhmm[:2]), minute=int(hhmm[3:]))
    cmds = []
    for c in raw["commands"]:
        deadline = at(c["deadline"]) if c.get("deadline") else None
        cmds.append((new_command(c["id"], c["case"], c["kind"], at(c["decided"]), 1, deadline), at(c["executed"])))
    return cmds, timedelta(hours=raw["broker_ttl_hours"])


def replay(policy):
    cmds, ttl = load_fixture()
    rows, totals = [], {"executed": 0, "correctly_skipped": 0, "wrongly_executed": 0, "wrongly_skipped": 0}
    for cmd, executed_at in cmds:
        still_valid = executed_at < cmd.valid_until
        if policy == "none":
            runs = True
        elif policy == "broker_ttl":
            runs = executed_at < cmd.decided_at + ttl
        else:
            runs = check(cmd, executed_at, cmd.case_version) is None
        if runs:
            totals["executed"] += 1
            if not still_valid:
                totals["wrongly_executed"] += 1
        elif still_valid:
            totals["wrongly_skipped"] += 1
        else:
            totals["correctly_skipped"] += 1
        rows.append({"case": cmd.case_id, "kind": cmd.kind, "valid_until": cmd.valid_until.isoformat(),
                     "executed_at": executed_at.isoformat(), "still_valid": still_valid, "ran": runs})
    return {"totals": totals, "rows": rows}


def summary():
    return {p: replay(p)["totals"] for p in ("none", "broker_ttl", "valid_until")}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rows", choices=("none", "broker_ttl", "valid_until"))
    ap.add_argument("--write", action="store_true", help="refresh expected.json")
    a = ap.parse_args(argv)
    if a.rows:
        for row in replay(a.rows)["rows"]:
            print(json.dumps(row))
        return 0
    s = summary()
    if a.write:
        (HERE / "expected.json").write_text(json.dumps(s, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(s, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
