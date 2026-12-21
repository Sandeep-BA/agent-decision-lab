"""An agent decides a return before a late event arrives: arrival time, a fixed wait, or a watermark.

Author: Sandeep Belgavi. Original teaching example for aicassindra.com.

Each synthetic return case at Belgavi's Book Store has a `return_scanned` event and, for some cases,
a `damage_reported` event up to 10 minutes later in event time. A refund decision covers the window
[scan, scan + 15 minutes] of event time: full refund without a damage report in the window, half refund
with one. Events reach the decision service after a delivery delay, and some are much later than others.

Three policies decide when the agent may draft the decision:

* on_arrival - as soon as the scan arrives,
* fixed_wait - a fixed number of minutes of arrival time after the scan arrives,
* watermark  - when the watermark (largest event time seen minus the allowed lateness) passes the window end.
               A damage report that arrives after the decision but belongs to the window triggers an amendment.

The simulation is deterministic (seeded). Standard library only; no model or network.
"""
from __future__ import annotations

import random

WINDOW = 15
DEFAULTS = dict(cases=400, spacing=3, damage_share=0.3, max_delay=6, tail_share=0.05, tail_delay=40,
                lateness=6, wait=21, seed=7)


def events(p):
    rnd = random.Random(p["seed"])
    out = []
    for i in range(p["cases"]):
        case = f"CASE-{4000 + i}"
        scan = i * p["spacing"]
        times = [("return_scanned", scan)]
        if rnd.random() < p["damage_share"]:
            times.append(("damage_reported", scan + rnd.randint(0, 10)))
        for kind, t in times:
            delay = rnd.randint(0, p["max_delay"])
            if rnd.random() < p["tail_share"]:
                delay = rnd.randint(p["max_delay"] + 1, p["tail_delay"])
            out.append({"case": case, "kind": kind, "event_time": t, "arrival": t + delay})
    out.sort(key=lambda e: (e["arrival"], e["event_time"], e["case"], e["kind"]))
    return out


def truth(evs):
    """The decision a reader with every event would make."""
    scans = {e["case"]: e["event_time"] for e in evs if e["kind"] == "return_scanned"}
    damaged = {e["case"] for e in evs if e["kind"] == "damage_reported" and e["event_time"] <= scans[e["case"]] + WINDOW}
    return {c: ("half" if c in damaged else "full") for c in scans}


def run(policy, **overrides):
    p = {**DEFAULTS, **overrides}
    if policy not in ("on_arrival", "fixed_wait", "watermark"):
        raise ValueError("unknown policy")
    evs = events(p)
    want = truth(evs)
    seen_damage, scan_at, scan_arrival = set(), {}, {}
    decided, amended, delays = {}, {}, []
    pending = []  # (due arrival minute for fixed_wait) or (window end event time for watermark), case
    max_event = -10**9

    def decide(case, now):
        decided[case] = "half" if case in seen_damage else "full"
        delays.append(now - (scan_at[case] + WINDOW))

    def flush(now, watermark):
        nonlocal pending
        keep = []
        for due, case in pending:
            ready = (policy == "fixed_wait" and now >= due) or (policy == "watermark" and watermark >= due)
            if ready:
                decide(case, now)
            else:
                keep.append((due, case))
        pending = keep

    for e in evs:
        now = e["arrival"]
        max_event = max(max_event, e["event_time"])
        flush(now, max_event - p["lateness"])
        c = e["case"]
        if e["kind"] == "return_scanned":
            scan_at[c], scan_arrival[c] = e["event_time"], now
            if policy == "on_arrival":
                decide(c, now)
            else:
                pending.append(((now + p["wait"]) if policy == "fixed_wait" else (e["event_time"] + WINDOW), c))
        else:
            in_window = c in scan_at and e["event_time"] <= scan_at[c] + WINDOW
            seen_damage.add(c)
            # A late, in-window damage report after a full refund was decided: the watermark policy amends.
            if policy == "watermark" and c in decided and in_window and decided[c] == "full":
                amended[c] = "half"
        flush(now, max_event - p["lateness"])
    last = evs[-1]["arrival"] if evs else 0
    for due, case in pending:  # the stream ends: every open window closes at its own due time, or now
        decide(case, max(last, due) if policy == "fixed_wait" else last)
    pending = []
    final = {c: amended.get(c, d) for c, d in decided.items()}
    wrong_first = sum(1 for c, d in decided.items() if d != want[c])
    return {
        "policy": policy,
        "cases": len(want),
        "wrong_first_decisions": wrong_first,
        "amendments": len(amended),
        "wrong_after_amendments": sum(1 for c, d in final.items() if d != want[c]),
        "median_minutes_after_window": sorted(delays)[len(delays) // 2] if delays else None,
        "max_minutes_after_window": max(delays) if delays else None,
    }


def main():
    print("policy      wrong first  amendments  wrong final  median wait after window  max")
    for pol in ("on_arrival", "fixed_wait", "watermark"):
        r = run(pol)
        print(f"{pol:<11} {r['wrong_first_decisions']:>11}  {r['amendments']:>10}  {r['wrong_after_amendments']:>11}  "
              f"{r['median_minutes_after_window']:>24}  {r['max_minutes_after_window']:>3}")
    print("watermark, allowed lateness from 0 to 40 minutes (tail delays up to 40):")
    for lateness in (0, 3, 6, 12, 24, 40):
        r = run("watermark", lateness=lateness)
        print(f"  lateness {lateness:>2}: wrong first {r['wrong_first_decisions']:>3}, amendments {r['amendments']:>3}, "
              f"median wait {r['median_minutes_after_window']:>3}")


if __name__ == "__main__":
    main()
