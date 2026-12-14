"""Competing agent workers with and without per-case serialization.

Author: Sandeep Belgavi. Companion to "One Case, One Agent Run at a Time: Per-Case
Serialization With Message Groups" on aicassindra.com.

A deterministic, one-second-tick simulation. Help-desk events for Belgavi's Book Store
arrive for several cases; one case is hot and receives several updates in quick
succession. W agent workers take events from one FIFO queue. Each agent run reads the
case at its start and writes a decision D seconds later.

Policies:
- free: any idle worker takes the oldest event, so two runs for one case can overlap.
- per_case: like a message group or session; an event waits while a run for its case
  is in flight, and workers skip ahead to events of other cases.
- per_case_coalesce: per_case, and when a worker takes an event it also absorbs the
  queued events of the same case that have arrived, so one run reads all of them.

A decision is stale when another run for the same case wrote a decision after this run
read the case and before it wrote: it decided without the newer information.
The JavaScript lab model (per-case-serialization lab) implements the same rules and
the tests compare both against expected_output.json.
"""
from __future__ import annotations

POLICIES = ("free", "per_case", "per_case_coalesce")


def arrivals(cases: int, hot_updates: int, gap: int) -> list[tuple[int, str]]:
    """Case 0 is hot: hot_updates events, gap seconds apart. Other cases get one event each, 2 s apart."""
    out = [(k * gap, "CASE-9300") for k in range(hot_updates)]
    out += [(1 + 2 * i, f"CASE-{9301 + i}") for i in range(cases - 1)]
    return sorted(out, key=lambda x: (x[0], x[1]))


def simulate(policy: str = "free", cases: int = 4, hot_updates: int = 3, gap: int = 2,
             run_seconds: int = 6, workers: int = 3, horizon: int = 5000) -> dict:
    if policy not in POLICIES:
        raise ValueError(f"unknown policy {policy}")
    for name, v, lo, hi in (("cases", cases, 1, 12), ("hot_updates", hot_updates, 1, 12), ("gap", gap, 0, 30),
                            ("run_seconds", run_seconds, 1, 60), ("workers", workers, 1, 12)):
        if not isinstance(v, int) or not lo <= v <= hi:
            raise ValueError(f"{name} must be an integer from {lo} to {hi}")
    events = [{"id": i, "t": t, "case": c} for i, (t, c) in enumerate(arrivals(cases, hot_updates, gap))]
    queue: list[dict] = []
    running: list[dict] = []
    finished: list[dict] = []
    case_writes: dict[str, int] = {}  # case -> time of last decision write
    trace: list[str] = []
    idle = workers
    pending = list(events)
    now = 0
    while (pending or queue or running) and now <= horizon:
        # 1. runs that end now write their decision
        for r in [r for r in running if r["end"] == now]:
            running.remove(r)
            last = case_writes.get(r["case"], -1)
            r["stale"] = last > r["start"]
            case_writes[r["case"]] = now
            finished.append(r)
            idle += 1
            trace.append(f"t={now} {r['case']} run of event(s) {r['events']} wrote a decision" + (" on stale input" if r["stale"] else ""))
        # 2. arrivals join the queue
        for e in [e for e in pending if e["t"] == now]:
            pending.remove(e)
            queue.append(e)
        # 3. idle workers take work
        while idle > 0:
            busy = {r["case"] for r in running}
            pick = None
            for e in queue:
                if policy == "free" or e["case"] not in busy:
                    pick = e
                    break
            if pick is None:
                break
            taken = [pick]
            if policy == "per_case_coalesce":
                taken += [e for e in queue if e is not pick and e["case"] == pick["case"]]
            for e in taken:
                queue.remove(e)
            overlap = pick["case"] in busy
            run = {"case": pick["case"], "events": [e["id"] for e in taken], "start": now, "end": now + run_seconds,
                   "wait": now - pick["t"], "overlap": overlap}
            running.append(run)
            idle -= 1
            trace.append(f"t={now} worker took {pick['case']} event(s) {run['events']} after waiting {run['wait']} s" + (" while another run for this case was in flight" if overlap else ""))
        now += 1
    waits = [e_wait for r in finished for e_wait in [r["wait"]]]
    return {
        "policy": policy,
        "inputs": {"cases": cases, "hot_updates": hot_updates, "gap": gap, "run_seconds": run_seconds, "workers": workers},
        "events": len(events),
        "runs": len(finished),
        "overlapping_runs": sum(1 for r in finished if r["overlap"]),
        "stale_decisions": sum(1 for r in finished if r["stale"]),
        "events_absorbed": sum(len(r["events"]) - 1 for r in finished),
        "unfinished_events": len(events) - sum(len(r["events"]) for r in finished),
        "max_wait": max(waits) if waits else 0,
        "finished_at": max((r["end"] for r in finished), default=0),
        "trace": trace,
    }


if __name__ == "__main__":
    import json
    for p in POLICIES:
        r = simulate(p)
        print(json.dumps({k: r[k] for k in r if k != "trace"}))
