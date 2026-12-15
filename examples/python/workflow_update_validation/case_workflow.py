"""A help-desk case workflow that accepts corrections as a signal and as a validated update. Author: Sandeep Belgavi.

The signal handler can only log what it did; the update validator rejects unknown fields, stale
revisions and closed cases before anything is written to history.
"""
from dataclasses import dataclass

from temporalio import workflow


@dataclass
class Correction:
    field: str
    value: str
    based_on_revision: int


@workflow.defn
class CaseWorkflow:
    def __init__(self) -> None:
        self.fields = {"order": "ORD-1001", "refund_reason": "damaged"}
        self.revision = 0
        self.log: list[str] = []
        self.closed = False

    @workflow.run
    async def run(self) -> dict:
        await workflow.wait_condition(lambda: self.closed)
        await workflow.wait_condition(workflow.all_handlers_finished)
        return {"fields": self.fields, "revision": self.revision, "log": self.log}

    @workflow.signal
    def correct_signal(self, c: Correction) -> None:
        # A signal cannot return an error to the sender: the workflow can only record what it did.
        if c.field not in self.fields or c.based_on_revision != self.revision:
            self.log.append(f"signal ignored: {c.field} at rev {c.based_on_revision}")
            return
        self.fields[c.field] = c.value
        self.revision += 1
        self.log.append(f"signal applied: {c.field}={c.value}")

    @workflow.update
    def correct(self, c: Correction) -> int:
        self.fields[c.field] = c.value
        self.revision += 1
        self.log.append(f"update applied: {c.field}={c.value}")
        return self.revision

    @correct.validator
    def validate_correct(self, c: Correction) -> None:
        if self.closed:
            raise ValueError("case is closed")
        if c.field not in self.fields:
            raise ValueError(f"unknown field {c.field}")
        if c.based_on_revision != self.revision:
            raise ValueError(f"stale: based on revision {c.based_on_revision}, case is at {self.revision}")

    @workflow.signal
    def close(self) -> None:
        self.closed = True
