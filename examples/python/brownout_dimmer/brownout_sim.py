"""Brownout of optional agent steps, compared with load shedding. Author: Sandeep Belgavi.

A one-second-tick simulation for the guide on brownout for agent workflows. Help-desk cases for
Belgavi's Book Store arrive at a fixed rate and wait in a FIFO queue for a fixed number of model-call
slots. Each case runs a required step and, when the dimmer allows, its optional steps. An incident
multiplies every step's duration. Every 5 s a controller reads the age of the oldest queued case and
moves the dimmer. No model provider or network is called; every input is synthetic.

The lab on aicassindra.com runs the same rules in JavaScript (daily-20261215-model.js).
"""
from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass

MODES = ("none", "shed", "brownout", "brownout_shed")
CONTROL_INTERVAL = 5
DEFAULTS = dict(arrivals=4, seconds=240, incident_start=60, incident_end=150, slowdown=2, slots=24,
                required_cost=2, optional_cost=3, target=10, dimmer_step=20, queue_limit=60)


@dataclass
class Dimmer:
    """Deterministic share of cases that run optional steps, moved by the oldest queued wait."""
    percent: int = 100
    acc: int = 0

    def admit_optional(self) -> bool:
        self.acc += self.percent
        if self.acc >= 100:
            self.acc -= 100
            return True
        return False

    def control(self, oldest_wait_s: float, target_s: float, step: int) -> int:
        if oldest_wait_s > target_s:
            self.percent = max(0, self.percent - step)
        elif oldest_wait_s * 2 < target_s:
            self.percent = min(100, self.percent + step)
        return self.percent


def _check(name, value, lo, hi):
    if not isinstance(value, int) or isinstance(value, bool) or not lo <= value <= hi:
        raise ValueError(f"{name} must be an integer from {lo} to {hi}")


def simulate(mode: str = "none", **overrides) -> dict:
    if mode not in MODES:
        raise ValueError(f"mode must be one of {', '.join(MODES)}")
    p = {**DEFAULTS, **overrides}
    for name, lo, hi in (("arrivals", 1, 20), ("seconds", 60, 600), ("incident_start", 0, 600), ("incident_end", 0, 600),
                         ("slowdown", 1, 6), ("slots", 1, 200), ("required_cost", 1, 30), ("optional_cost", 0, 30),
                         ("target", 1, 120), ("dimmer_step", 5, 50), ("queue_limit", 1, 2000)):
        _check(name, p[name], lo, hi)
    if p["incident_end"] < p["incident_start"]:
        raise ValueError("incident_end must not be before incident_start")
    dims = mode in ("brownout", "brownout_shed")
    sheds = mode in ("shed", "brownout_shed")
    dimmer = Dimmer()
    min_dimmer = 100
    next_id, rejected, optional_run, optional_skipped, completed, started = 1, 0, 0, 0, 0, 0
    max_wait = max_queue = 0
    queue: list[tuple[int, int]] = []
    busy: list[int] = []
    waits: list[int] = []
    for t in range(p["seconds"]):
        mult = p["slowdown"] if p["incident_start"] <= t < p["incident_end"] else 1
        still = [u for u in busy if u > t]
        completed += len(busy) - len(still)
        busy = still
        for _ in range(p["arrivals"]):
            if sheds and len(queue) >= p["queue_limit"]:
                rejected += 1
            else:
                queue.append((next_id, t))
            next_id += 1
        while len(busy) < p["slots"] and queue:
            _, arrived = queue.pop(0)
            run_optional = False
            if p["optional_cost"] > 0:
                if dims:
                    run_optional = dimmer.admit_optional()
                else:
                    run_optional = True
                if run_optional:
                    optional_run += 1
                else:
                    optional_skipped += 1
            busy.append(t + (p["required_cost"] + (p["optional_cost"] if run_optional else 0)) * mult)
            started += 1
            w = t - arrived
            waits.append(w)
            max_wait = max(max_wait, w)
        max_queue = max(max_queue, len(queue))
        if t > 0 and t % CONTROL_INTERVAL == 0 and dims:
            oldest = t - queue[0][1] if queue else 0
            min_dimmer = min(min_dimmer, dimmer.control(oldest, p["target"], p["dimmer_step"]))
    ordered = sorted(waits)
    p95 = ordered[min(len(ordered) - 1, math.ceil(0.95 * len(ordered)) - 1)] if ordered else 0
    still_queued = len(queue)
    outcome = "normal"
    if max_wait > 3 * p["target"] or still_queued > p["slots"]:
        outcome = "overloaded"
    elif rejected:
        outcome = "cases_rejected"
    elif optional_skipped:
        outcome = "degraded_optional_steps"
    return {"mode": mode, "outcome": outcome, "arrived": next_id - 1, "started": started, "completed": completed,
            "rejected": rejected, "still_queued": still_queued, "optional_run": optional_run,
            "optional_skipped": optional_skipped, "max_wait": max_wait, "p95_wait": p95, "max_queue": max_queue,
            "min_dimmer": min_dimmer, "final_dimmer": dimmer.percent}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true", help="print full result rows as JSON")
    args = ap.parse_args()
    rows = [simulate(m) for m in MODES]
    if args.json:
        print(json.dumps(rows, indent=1))
        return
    print(f"{'mode':15} {'outcome':25} rejected still_queued max_wait optional_skipped")
    for r in rows:
        print(f"{r['mode']:15} {r['outcome']:25} {r['rejected']:8} {r['still_queued']:12} {r['max_wait']:7}s "
              f"{r['optional_skipped']} of {r['optional_run'] + r['optional_skipped']}")


if __name__ == "__main__":
    main()
