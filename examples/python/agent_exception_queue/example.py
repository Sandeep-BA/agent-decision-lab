"""Author: Sandeep Belgavi. Original synthetic model; no model, queue or service is contacted.

Deterministic rules pass most records straight through; rejected records go to a
person, to an agent that proposes a fix, to an agent that applies confident fixes,
or (the anti-pattern) every record goes to the agent. One step per hour, whole
records, floor rounding at each split. The same rules drive the interactive lab
at https://aicassindra.com/labs/system_design/agent_exception_queue_capacity.html.
"""
import json
import math
import sys
from pathlib import Path

ROUTES = ("human_only", "agent_proposes", "agent_auto", "agent_everything")


def _int(p, k, lo, hi):
    v = p[k]
    if not isinstance(v, int) or isinstance(v, bool) or not lo <= v <= hi:
        raise ValueError(f"{k} must be a whole number from {lo} to {hi}")
    return v


def run(p):
    q = {k: _int(p, k, lo, hi) for k, lo, hi in (("volume", 0, 100000), ("rejectPct", 0, 100), ("autoPct", 0, 100),
                                                ("wrongPct", 0, 100), ("reviewers", 0, 500), ("scratchMin", 1, 240),
                                                ("reviewMin", 1, 240), ("hours", 1, 72))}
    route = p["route"]
    if route not in ROUTES:
        raise ValueError("unknown route")
    if q["reviewMin"] > q["scratchMin"]:
        raise ValueError("reviewing a proposal cannot take longer than handling the case from scratch")
    backlog = wrong_total = calls_total = auto_total = straight = bypassed = 0
    rows = []
    for h in range(1, q["hours"] + 1):
        exceptions = q["volume"] * q["rejectPct"] // 100
        passed = q["volume"] - exceptions
        minutes, auto, calls, wrong = q["scratchMin"], 0, 0, 0
        if route == "human_only":
            to_human = exceptions
        elif route == "agent_proposes":
            calls, to_human, minutes = exceptions, exceptions, q["reviewMin"]
        elif route == "agent_auto":
            calls = exceptions
            auto = exceptions * q["autoPct"] // 100
            wrong = auto * q["wrongPct"] // 100
            to_human, minutes = exceptions - auto, q["reviewMin"]
        else:
            calls = q["volume"]
            auto = q["volume"] * q["autoPct"] // 100
            wrong = auto * q["wrongPct"] // 100
            to_human, minutes = q["volume"] - auto, q["reviewMin"]
            bypassed += passed
        capacity = q["reviewers"] * 60 // minutes
        done = min(backlog + to_human, capacity)
        backlog = backlog + to_human - done
        wrong_total += wrong
        calls_total += calls
        auto_total += auto
        straight += 0 if route == "agent_everything" else passed
        rows.append({"hour": h, "exceptions": exceptions, "agent_calls": calls, "auto_applied": auto,
                     "wrong_auto_applied": wrong, "to_review": to_human, "reviewed": done, "backlog": backlog})
    if backlog == 0:
        clear = 0
    elif q["reviewers"] == 0:
        clear = "never"
    else:
        per = q["reviewers"] * 60 // (q["scratchMin"] if route == "human_only" else q["reviewMin"])
        clear = math.ceil(backlog / per)
    return {"metrics": {"straight_through": straight, "agent_calls": calls_total, "auto_applied": auto_total,
                        "wrong_auto_applied": wrong_total, "backlog_end": backlog, "hours_to_clear": clear,
                        "rule_decisions_bypassed": bypassed}, "rows": rows}


def main():
    here = Path(__file__).parent
    fixtures = json.loads((here / "fixtures.json").read_text(encoding="utf-8"))["scenarios"]
    out = {name: run(p)["metrics"] for name, p in fixtures.items()}
    print(json.dumps(out, indent=2))
    if "--write" in sys.argv:
        (here / "expected.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
