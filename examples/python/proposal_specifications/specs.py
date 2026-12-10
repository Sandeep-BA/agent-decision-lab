"""Composable specifications that check an agent's refund proposal and explain which clause failed.

Author: Sandeep Belgavi. Synthetic Belgavi's Book Store data; no model is called.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Proposal:
    case_id: str
    order_total: float
    refund: float
    delivered_on: date
    decided_on: date
    condition: str          # "unopened", "opened", "damaged"
    refunds_this_year: int
    customer_tier: str      # "standard" or "member"


@dataclass
class Result:
    name: str
    ok: bool
    reason: str
    children: list["Result"]

    def failed_leaves(self) -> list["Result"]:
        # Only a failing node explains a rejection; a passing "any of" contributes nothing.
        if self.ok:
            return []
        if not self.children:
            return [self]
        return [leaf for c in self.children for leaf in c.failed_leaves()]

    def lines(self, depth: int = 0) -> list[str]:
        mark = "pass" if self.ok else "FAIL"
        out = [f"{'  ' * depth}{mark} {self.name}: {self.reason}"]
        for c in self.children:
            out += c.lines(depth + 1)
        return out


class Spec:
    name = "spec"

    def check(self, p: Proposal) -> Result:  # pragma: no cover - interface
        raise NotImplementedError

    def sql(self) -> str:  # pragma: no cover - interface
        raise NotImplementedError

    def __and__(self, other: "Spec") -> "Spec":
        return AllOf(self, other)

    def __or__(self, other: "Spec") -> "Spec":
        return AnyOf(self, other)


class Leaf(Spec):
    def __init__(self, name, test, reason, sql):
        self.name, self._test, self._reason, self._sql = name, test, reason, sql

    def check(self, p):
        ok = bool(self._test(p))
        return Result(self.name, ok, self._reason(p), [])

    def sql(self):
        return self._sql


class AllOf(Spec):
    def __init__(self, *parts):
        self.parts = tuple(x for s in parts for x in (s.parts if isinstance(s, AllOf) else (s,)))
        self.name = "all of"

    def check(self, p):
        rs = [s.check(p) for s in self.parts]  # evaluate every clause, so the explanation is complete
        return Result(self.name, all(r.ok for r in rs), f"{sum(r.ok for r in rs)} of {len(rs)} hold", rs)

    def sql(self):
        return "(" + " AND ".join(s.sql() for s in self.parts) + ")"


class AnyOf(Spec):
    def __init__(self, *parts):
        self.parts = tuple(x for s in parts for x in (s.parts if isinstance(s, AnyOf) else (s,)))
        self.name = "any of"

    def check(self, p):
        rs = [s.check(p) for s in self.parts]
        return Result(self.name, any(r.ok for r in rs), f"{sum(r.ok for r in rs)} of {len(rs)} hold", rs)

    def sql(self):
        return "(" + " OR ".join(s.sql() for s in self.parts) + ")"


def days(p):
    return (p.decided_on - p.delivered_on).days


WITHIN_WINDOW = Leaf("within return window",
                     lambda p: days(p) <= (30 if p.customer_tier == "member" else 14),
                     lambda p: f"{days(p)} days since delivery, limit {30 if p.customer_tier == 'member' else 14}",
                     "(decided_on - delivered_on) <= CASE WHEN customer_tier = 'member' THEN 30 ELSE 14 END")
NOT_ABOVE_TOTAL = Leaf("refund not above order total",
                       lambda p: p.refund <= p.order_total,
                       lambda p: f"refund {p.refund:.2f}, order total {p.order_total:.2f}",
                       "refund <= order_total")
UNOPENED = Leaf("book unopened", lambda p: p.condition == "unopened",
                lambda p: f"condition {p.condition}", "condition = 'unopened'")
DAMAGED = Leaf("arrived damaged", lambda p: p.condition == "damaged",
               lambda p: f"condition {p.condition}", "condition = 'damaged'")
FEW_REFUNDS = Leaf("fewer than 3 refunds this year", lambda p: p.refunds_this_year < 3,
                   lambda p: f"refunds this year: {p.refunds_this_year}", "refunds_this_year < 3")
SMALL = Leaf("refund at most 2000", lambda p: p.refund <= 2000,
             lambda p: f"refund {p.refund:.2f}", "refund <= 2000")

# The policy the refund service owns. The agent proposes; this decides.
AUTO_REFUND = NOT_ABOVE_TOTAL & WITHIN_WINDOW & (UNOPENED | DAMAGED) & FEW_REFUNDS & SMALL


def decide(p: Proposal, spec: Spec = AUTO_REFUND) -> dict:
    r = spec.check(p)
    return {"case": p.case_id, "approved": r.ok, "failed": [x.name for x in r.failed_leaves()],
            "explanation": r.lines()}


FIXTURES = [
    Proposal("CASE-8101", 450.0, 450.0, date(2026, 11, 20), date(2026, 11, 28), "unopened", 0, "standard"),
    Proposal("CASE-8102", 450.0, 450.0, date(2026, 11, 1), date(2026, 11, 28), "opened", 1, "standard"),
    Proposal("CASE-8103", 450.0, 500.0, date(2026, 11, 20), date(2026, 11, 28), "damaged", 0, "member"),
    Proposal("CASE-8104", 3200.0, 2400.0, date(2026, 11, 10), date(2026, 11, 28), "damaged", 3, "member"),
]

if __name__ == "__main__":
    import json
    out = [decide(p) for p in FIXTURES]
    out.append({"sql": "SELECT case_id FROM refund_proposals WHERE " + AUTO_REFUND.sql()})
    print(json.dumps(out, indent=2))
