"""Versioned control state and step-boundary workers. Author: Sandeep Belgavi."""
from dataclasses import dataclass, field, replace


@dataclass(frozen=True)
class Control:
    version: int
    intake: dict = field(default_factory=lambda: {"refund": "open", "exchange": "open", "address": "open"})
    drain: bool = False
    drafting_model: str = "drafter-2026-11"


class Store:
    def __init__(self):
        self.current = Control(1)
        self.acks = {}

    def publish(self, **changes):
        self.current = replace(self.current, version=self.current.version + 1, **changes)
        return self.current

    def ack(self, worker, version, in_flight, state):
        self.acks[worker] = {"applied_version": version, "in_flight": in_flight, "state": state}

    def lagging(self):
        return sorted(w for w, a in self.acks.items() if a["applied_version"] < self.current.version)


class Worker:
    def __init__(self, name, store):
        self.name, self.store, self.applied = name, store, store.current
        self.runs = {}          # run id -> {"step": int, "in_tool_call": bool, "blocked": bool, "models": []}
        self.log = []

    def offer(self, version):
        if version < self.applied.version:
            raise ValueError(f"{self.name} refuses version {version}; already applied {self.applied.version}")

    def at_step_boundary(self):
        """Apply the latest control state unless a tool call is in flight."""
        if any(r["in_tool_call"] for r in self.runs.values()):
            # Still report the version in force, so a lagging worker is visible.
            self.store.ack(self.name, self.applied.version, len(self.runs), "running")
            return False
        desired = self.store.current
        self.offer(desired.version)
        if desired.version != self.applied.version:
            self.log.append(("control_applied", desired.version, self.applied.version))
            self.applied = desired
        state = "drained" if self.applied.drain and not self.runs else "running"
        self.store.ack(self.name, self.applied.version, len(self.runs), state)
        return True

    def may_dequeue(self, kind):
        return not self.applied.drain and self.applied.intake.get(kind, "open") == "open"

    def step(self, run_id):
        run = self.runs[run_id]
        if run["blocked"]:
            return
        run["models"].append(self.applied.drafting_model)
        run["step"] += 1
        if run["step"] >= 3:
            del self.runs[run_id]
