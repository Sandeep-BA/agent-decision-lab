"""Replay the guide's alias attempts. Author: Sandeep Belgavi.

Each attempt starts from the fixture state; the permission check alone is shown for the scratch roles,
and the full guarded cutover for the release role.
"""
import json
from pathlib import Path

from cutover import can_repoint, cutover

DATA = json.loads(Path(__file__).with_name("fixtures.json").read_text(encoding="utf-8"))


def replay() -> list[dict]:
    rows = []
    for a in DATA["attempts"]:
        aliases = dict(DATA["aliases"])
        audit = []
        role = DATA["roles"][a["role"]]
        allowed, why = can_repoint(role, a["alias"], aliases[a["alias"]], a["new"])
        result = cutover(aliases, DATA["collections"], role, a["alias"], a["new"],
                         DATA["expected_count"], DATA["probes"], audit) if a["role"] == "catalog-release" else None
        rows.append({"role": a["role"], "server": role["server"], "to": a["new"],
                     "permission": why, "cutover": result, "audit": audit, "alias_now": aliases[a["alias"]]})
    return rows


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
