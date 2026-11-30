"""An agent reads stock that an in-flight order saga has reserved, then commits a supplier reorder.

Author: Sandeep Belgavi. Original teaching model for
https://aicassindra.com/blogs/system_design/agent_reads_saga_intermediate_state.html

Belgavi's Book Store: an order saga reserves copies of one ISBN, then either completes (the copies
ship) or compensates (the reservation is released because payment failed). Meanwhile a reorder agent
reads availability, thinks for a while, and may commit a supplier purchase order when availability
looks low. The question is whether that purchase order was decided on a value the saga later undid.

Read modes:
  raw          the read tool returns on_hand - reserved, pending reservations counted as sold
  pending      the read tool returns on_hand, committed_reserved and pending_reserved separately;
               the agent defers while anything relevant is pending
  version      raw read plus the row version; the commit is rejected if the version changed
               between read and commit, and the agent re-reads once and re-decides
Times are minutes after the saga starts. All data is synthetic.
"""
import json
import sys
from pathlib import Path

MODES = ("raw", "pending", "version")
OUTCOMES = ("compensate", "complete")


def validate(p):
    for k in ("on_hand", "reserve_qty", "threshold", "reorder_qty"):
        if not isinstance(p[k], int) or p[k] < 0 or p[k] > 10000:
            raise ValueError(f"{k} must be an integer from 0 to 10000")
    if p["reserve_qty"] > p["on_hand"]:
        raise ValueError("cannot reserve more than on hand")
    for k in ("reserve_at", "resolve_at", "read_at", "think"):
        if not (0 <= p[k] <= 10000):
            raise ValueError(f"{k} must be from 0 to 10000 minutes")
    if p["resolve_at"] <= p["reserve_at"]:
        raise ValueError("the saga must resolve after it reserves")
    if p["mode"] not in MODES:
        raise ValueError("mode must be raw, pending or version")
    if p["outcome"] not in OUTCOMES:
        raise ValueError("outcome must be compensate or complete")


def state_at(p, t):
    """Stock row at minute t: on_hand, reserved, pending flag, version."""
    if t < p["reserve_at"]:
        return {"on_hand": p["on_hand"], "reserved": 0, "pending": False, "version": 1}
    if t < p["resolve_at"]:
        return {"on_hand": p["on_hand"], "reserved": p["reserve_qty"], "pending": True, "version": 2}
    if p["outcome"] == "compensate":
        return {"on_hand": p["on_hand"], "reserved": 0, "pending": False, "version": 3}
    return {"on_hand": p["on_hand"] - p["reserve_qty"], "reserved": 0, "pending": False, "version": 3}


def available(s):
    return s["on_hand"] - s["reserved"]


def run(p):
    validate(p)
    trace = [
        f"Setup: on hand {p['on_hand']}, saga reserves {p['reserve_qty']} at minute {p['reserve_at']} and "
        f"{'compensates' if p['outcome'] == 'compensate' else 'completes'} at minute {p['resolve_at']}; agent reads at "
        f"minute {p['read_at']}, thinks {p['think']} min, reorders {p['reorder_qty']} when availability is at or below "
        f"{p['threshold']}; read mode {p['mode']}."
    ]
    t, rereads, rejected, deferred = p["read_at"], 0, 0, False
    while True:
        s = state_at(p, t)
        seen = available(s)
        commit_at = t + p["think"]
        if p["mode"] == "pending" and s["pending"]:
            trace.append(f"Minute {t}: read on_hand {s['on_hand']} with {s['reserved']} pending; the agent defers instead of deciding.")
            deferred = True
            t = p["resolve_at"]
            rereads += 1
            continue
        trace.append(f"Minute {t}: read availability {seen} (version {s['version']}{', reservation pending' if s['pending'] else ''}).")
        wants = seen <= p["threshold"]
        if p["mode"] == "version" and wants and state_at(p, commit_at)["version"] != s["version"] and rereads == 0:
            rejected += 1
            rereads += 1
            trace.append(f"Minute {commit_at}: commit rejected, version moved to {state_at(p, commit_at)['version']}; re-read.")
            t = commit_at
            continue
        break
    final = state_at(p, 10**9)
    at_commit = state_at(p, commit_at)
    if wants:
        trace.append(f"Minute {commit_at}: purchase order for {p['reorder_qty']} copies committed (availability at commit {available(at_commit)}).")
    else:
        trace.append(f"Minute {commit_at}: no reorder; availability {seen} is above {p['threshold']}.")
    stale = wants and available(final) > p["threshold"]
    trace.append(f"Final: availability {available(final)} after the saga {'compensated' if p['outcome'] == 'compensate' else 'completed'}; "
                 + ("the purchase order rests on a value that was undone." if stale else "the decision matches the final state."))
    return {
        "metrics": {
            "decision": "reorder" if wants else "no reorder",
            "availability_read": seen,
            "availability_at_commit": available(at_commit),
            "availability_final": available(final),
            "decided_on_undone_value": "yes" if stale else "no",
            "commits_rejected": rejected,
            "deferred": "yes" if deferred else "no",
            "decision_minute": commit_at,
        },
        "trace": trace,
    }


def sweep(p, horizon=60):
    """Over whole-minute read times in [0, horizon): how many decisions rest on an undone value,
    and how many commit a value that changed after it was read."""
    undone = stale = 0
    for minute in range(horizon):
        m = run(dict(p, read_at=minute))["metrics"]
        undone += m["decided_on_undone_value"] == "yes"
        stale += m["availability_read"] != m["availability_at_commit"]
    return {"undone": undone, "changed_before_commit": stale}


def main():
    fixtures = json.loads(Path(__file__).with_name("fixtures.json").read_text(encoding="utf-8"))
    out = {name: run(p)["metrics"] for name, p in fixtures["scenarios"].items()}
    base = fixtures["scenarios"]["raw_compensate"]
    # The saga window is as long as the slowest step between reserve and resolve; an agent step makes it minutes.
    out["sweep_by_saga_window"] = {str(w): sweep(dict(base, reserve_at=10, resolve_at=10 + w, think=0)) for w in (1, 10, 30)}
    out["sweep_by_think_time"] = {str(th): sweep(dict(base, think=th)) for th in (0, 5, 20)}
    json.dump(out, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
