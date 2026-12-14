"""Scheduler, agent and supervisor around durable step records.

Author: Sandeep Belgavi. Companion to "Scheduler Agent Supervisor for Agent Runs: Step
Records, Leases and a Supervisor That Decides" on aicassindra.com.

A deterministic simulation. The scheduler writes one step record per planned step of a
help-desk case for Belgavi's Book Store. Agent workers claim a step (lease), run it and
write the result. A supervisor sweeps the step records on a fixed interval and decides
what to do with steps whose lease has expired: retry, reconcile first, or escalate.

Fault injection is scripted, not random: a stalled worker finishes after its lease
expired; a crashed worker never finishes; a step whose effect is external (issue a
store credit) may have run before the worker died.

Supervisor variants:
- blind: reset expired steps to pending; workers write results without a version check.
- versioned: every write is conditional on the record version, so a late worker cannot
  overwrite the retry's result.
- versioned_reconcile: as versioned, and a step with an external effect is reconciled
  (look up the credit by its idempotency reference) before it is retried.
"""
from __future__ import annotations

from dataclasses import dataclass, field

LEASE = 30
SWEEP_EVERY = 10
MAX_ATTEMPTS = 3


@dataclass
class Step:
    case: str
    name: str
    external_effect: bool
    state: str = "pending"  # pending, running, done, escalated
    attempt: int = 0
    version: int = 0
    lease_until: int = 0
    owner: str | None = None
    result: str | None = None


@dataclass
class Effects:
    credits: dict[str, int] = field(default_factory=dict)  # idempotency reference -> times applied

    def apply(self, ref: str) -> None:
        self.credits[ref] = self.credits.get(ref, 0) + 1

    def exists(self, ref: str) -> bool:
        return ref in self.credits


def plan(case: str) -> list[Step]:
    return [Step(case, "classify_request", False), Step(case, "check_return_window", False),
            Step(case, "issue_store_credit", True), Step(case, "draft_reply", False)]


def simulate(variant: str, faults: dict[tuple[str, str, int], tuple[str, int]], cases: int = 3,
             horizon: int = 400, work_time: int = 8) -> dict:
    """faults maps (case, step, attempt) to ('stall', finish_after) or ('crash', effect_applied 0/1)."""
    assert variant in ("blind", "versioned", "versioned_reconcile"), variant
    steps = [s for i in range(cases) for s in plan(f"CASE-{9100 + i}")]
    effects = Effects()
    events: list[tuple[int, str]] = []
    pending_finishes: list[tuple[int, Step, int, str]] = []  # (time, step, version_at_claim, worker)
    lost_overwrites = 0
    stale_rejected = 0
    reconciled = 0

    def ref(s: Step) -> str:
        return f"{s.case}:{s.name}"

    def next_runnable(case: str) -> Step | None:
        for s in steps:
            if s.case != case:
                continue
            if s.state == "pending":
                return s
            if s.state in ("running", "escalated"):
                return None
        return None

    for now in range(0, horizon + 1):
        # workers finish
        for item in [p for p in pending_finishes if p[0] == now]:
            pending_finishes.remove(item)
            _, s, claimed_version, worker = item
            if variant != "blind" and s.version != claimed_version:
                stale_rejected += 1
                events.append((now, f"{worker} late result for {ref(s)} rejected (version {claimed_version} != {s.version})"))
                continue
            if s.state == "done":
                lost_overwrites += 1
                events.append((now, f"{worker} overwrote the finished result of {ref(s)}"))
            s.state, s.result, s.owner = "done", f"by {worker}", None
            s.version += 1
        # supervisor sweep
        if now % SWEEP_EVERY == 0:
            for s in steps:
                if s.state != "running" or now < s.lease_until:
                    continue
                if s.attempt >= MAX_ATTEMPTS:
                    s.state = "escalated"
                    s.version += 1
                    events.append((now, f"supervisor escalated {ref(s)} after {s.attempt} attempts"))
                    continue
                if variant == "versioned_reconcile" and s.external_effect and effects.exists(ref(s)):
                    s.state, s.result, s.owner = "done", "reconciled: credit already issued", None
                    s.version += 1
                    reconciled += 1
                    events.append((now, f"supervisor reconciled {ref(s)}: effect found, marked done"))
                    continue
                s.state, s.owner = "pending", None
                if variant != "blind":
                    s.version += 1
                events.append((now, f"supervisor reset {ref(s)} for attempt {s.attempt + 1}"))
        # scheduler hands the next pending step of each case to a worker
        for i in range(cases):
            s = next_runnable(f"CASE-{9100 + i}")
            if s is None or s.state != "pending":
                continue
            s.attempt += 1
            s.state, s.owner, s.lease_until = "running", f"worker-{s.attempt}", now + LEASE
            s.version += 1
            fault = faults.get((s.case, s.name, s.attempt))
            if fault is None:
                if s.external_effect:
                    effects.apply(ref(s))
                pending_finishes.append((now + work_time, s, s.version, s.owner))
            elif fault[0] == "stall":
                if s.external_effect:
                    effects.apply(ref(s))
                pending_finishes.append((now + fault[1], s, s.version, s.owner))
            elif fault[0] == "crash":
                if s.external_effect and fault[1]:
                    effects.apply(ref(s))  # the credit went out, then the worker died
    duplicates = sum(n - 1 for n in effects.credits.values() if n > 1)
    return {
        "variant": variant,
        "steps": len(steps),
        "done": sum(1 for s in steps if s.state == "done"),
        "escalated": sum(1 for s in steps if s.state == "escalated"),
        "attempts": sum(s.attempt for s in steps),
        "duplicate_credits": duplicates,
        "late_results_overwrote": lost_overwrites,
        "late_results_rejected": stale_rejected,
        "reconciled_without_retry": reconciled,
        "events": events,
    }


FAULTS = {
    ("CASE-9100", "check_return_window", 1): ("stall", 45),   # finishes 15 s after its lease
    ("CASE-9101", "issue_store_credit", 1): ("crash", 1),     # credit issued, worker died
    ("CASE-9102", "classify_request", 1): ("crash", 0),
    ("CASE-9102", "classify_request", 2): ("crash", 0),
    ("CASE-9102", "classify_request", 3): ("crash", 0),       # never succeeds: escalate
}


if __name__ == "__main__":
    import json
    for v in ("blind", "versioned", "versioned_reconcile"):
        r = simulate(v, FAULTS)
        print(json.dumps({k: r[k] for k in r if k != "events"}))
        for t, e in r["events"]:
            print(f"   t={t:<4} {e}")
