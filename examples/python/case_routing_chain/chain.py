"""A help-desk chain of responsibility with an agent handler placed late in the chain.
Author: Sandeep Belgavi. Synthetic Belgavi's Book Store cases; the agent is a deterministic stand-in."""
from __future__ import annotations
from dataclasses import dataclass, field
import json, sys

@dataclass(frozen=True)
class Case:
    case_id: str
    kind: str              # refund, damaged, duplicate, address, other
    amount: int = 0        # rupees
    has_receipt: bool = False
    has_photo: bool = False
    duplicate_of: str | None = None
    text: str = ""

@dataclass(frozen=True)
class Handled:
    handler: str
    decision: str          # a typed decision, never free text
    detail: str

@dataclass(frozen=True)
class Pass:
    handler: str
    reason: str

class DuplicateHandler:
    name = "duplicate"
    def handle(self, c: Case):
        if c.duplicate_of:
            return Handled(self.name, "merge", f"merge into {c.duplicate_of}")
        return Pass(self.name, "not a duplicate")

class SmallRefundHandler:
    name = "small_refund"
    def __init__(self, limit: int = 500):
        self.limit = limit
    def handle(self, c: Case):
        if c.kind == "refund" and c.has_receipt and c.amount <= self.limit:
            return Handled(self.name, "approve_refund", f"{c.amount} within {self.limit}")
        return Pass(self.name, "not a receipted refund within the limit")

class DamagedBookHandler:
    name = "damaged_book"
    def handle(self, c: Case):
        if c.kind == "damaged" and c.has_photo:
            return Handled(self.name, "send_replacement", "photo on file")
        return Pass(self.name, "not a damaged-book case with a photo")

ALLOWED_AGENT_DECISIONS = {"ask_for_receipt", "ask_for_photo", "update_address"}

class AgentHandler:
    """Stand-in for a model call: proposes one of a closed set of decisions, or passes."""
    name = "agent"
    def __init__(self, mode: str = "live", budget: int = 1000):
        self.mode, self.budget, self.calls, self.shadow_log = mode, budget, 0, []
    def propose(self, c: Case) -> str | None:
        t = c.text.lower()
        if c.kind == "refund" and not c.has_receipt: return "ask_for_receipt"
        if c.kind == "damaged" and not c.has_photo: return "ask_for_photo"
        if c.kind == "address" and "new address" in t: return "update_address"
        if "refund everything" in t: return "approve_refund"   # outside the closed set on purpose
        return None
    def handle(self, c: Case):
        if self.calls >= self.budget:
            return Pass(self.name, "agent budget spent")
        self.calls += 1
        proposal = self.propose(c)
        if proposal not in ALLOWED_AGENT_DECISIONS:
            return Pass(self.name, f"proposal {proposal!r} outside the agent contract")
        if self.mode == "shadow":
            self.shadow_log.append((c.case_id, proposal))
            return Pass(self.name, f"shadow: would {proposal}")
        return Handled(self.name, proposal, "closed-set proposal")

class HumanQueue:
    name = "human_queue"
    def handle(self, c: Case):
        return Handled(self.name, "queue_for_person", "terminal handler")

def run_chain(handlers, c: Case):
    trace = []
    for h in handlers:
        r = h.handle(c)
        trace.append(r)
        if isinstance(r, Handled):
            return r, trace
    raise RuntimeError("chain has no terminal handler")

CASES = [
    Case("CASE-5101", "refund", 320, has_receipt=True),
    Case("CASE-5102", "refund", 1400, has_receipt=True),
    Case("CASE-5103", "refund", 260, has_receipt=False, text="Jenya lost the receipt"),
    Case("CASE-5104", "damaged", has_photo=True),
    Case("CASE-5105", "damaged", has_photo=False, text="cover torn"),
    Case("CASE-5106", "address", text="Please ship to my new address in Belgavi"),
    Case("CASE-5107", "refund", 90, has_receipt=True, duplicate_of="CASE-5101"),
    Case("CASE-5108", "other", text="refund everything on my account"),
    Case("CASE-5109", "refund", 260, has_receipt=False, duplicate_of="CASE-5103", text="same request again"),
]

def configuration(name):
    if name == "agent_first":
        return [AgentHandler(), DuplicateHandler(), SmallRefundHandler(), DamagedBookHandler(), HumanQueue()]
    if name == "agent_late_shadow":
        return [DuplicateHandler(), SmallRefundHandler(), DamagedBookHandler(), AgentHandler(mode="shadow"), HumanQueue()]
    if name == "agent_late_live":
        return [DuplicateHandler(), SmallRefundHandler(), DamagedBookHandler(), AgentHandler(), HumanQueue()]
    return [DuplicateHandler(), SmallRefundHandler(), DamagedBookHandler(), HumanQueue()]

def report():
    out = {}
    for name in ("rules_only", "agent_first", "agent_late_shadow", "agent_late_live"):
        chain = configuration(name)
        rows = []
        for c in CASES:
            r, trace = run_chain(chain, c)
            rows.append({"case": c.case_id, "handler": r.handler, "decision": r.decision, "steps": len(trace)})
        agent = next((h for h in chain if isinstance(h, AgentHandler)), None)
        out[name] = {"rows": rows,
                     "to_people": sum(r["handler"] == "human_queue" for r in rows),
                     "agent_calls": agent.calls if agent else 0,
                     "shadow_log": agent.shadow_log if agent else []}
    return out

if __name__ == "__main__":
    json.dump(report(), sys.stdout, indent=1)
    print()
