"""Decide whether a tool result can support "there is none". Author: Sandeep Belgavi. Standard library only.

A result envelope says what was asked (scope), whether every matching row is present (complete), and how to continue.
"""
from dataclasses import dataclass, field

FOUND, ABSENT, UNSETTLED = "found", "absent", "unsettled"


@dataclass(frozen=True)
class Envelope:
    items: tuple
    complete: bool | None          # None means the tool did not say
    scope: dict = field(default_factory=dict)
    next_cursor: str | None = None


def settle(case_id, envelope, needed_scope=None):
    """FOUND needs one row. ABSENT needs a complete result over the scope the question asked about."""
    if any(row["case"] == case_id for row in envelope.items):
        return FOUND, "the case is in the result"
    if envelope.next_cursor:
        return UNSETTLED, "there are more pages"
    if envelope.complete is not True:
        return UNSETTLED, "the tool did not declare the result complete"
    for key, value in (needed_scope or {}).items():
        if envelope.scope.get(key) != value:
            return UNSETTLED, f"the search covered {key}={envelope.scope.get(key)}, the question needs {value}"
    return ABSENT, "a complete result over the needed scope does not contain the case"


def release(claim, verdict):
    """Gate the model's claim ("yes", "no" or "unknown") with the verdict computed from the evidence."""
    if claim == "no" and verdict != ABSENT:
        return False
    if claim == "yes" and verdict != FOUND:
        return False
    return claim in ("yes", "no", "unknown")


def read_all(fetch, max_pages=10):
    """Follow cursors up to a budget. When the budget ends first, the result stays incomplete."""
    items, cursor, scope = [], None, {}
    for _ in range(max_pages):
        page = fetch(cursor)
        items += page.items
        scope = page.scope
        cursor = page.next_cursor
        if not cursor:
            return Envelope(tuple(items), page.complete, scope)
    return Envelope(tuple(items), False, scope, cursor)


REFUNDS = tuple({"case": f"CASE-{2600 + i}", "refund": "paid"} for i in range(23))


def list_refunds(cursor=None, size=5, year=2026):
    start = int(cursor or 0)
    end = start + size
    more = end < len(REFUNDS)
    return Envelope(REFUNDS[start:end], not more, {"year": year}, str(end) if more else None)


def main():
    need = {"year": 2026}
    first = list_refunds()
    bare = Envelope(first.items, None)
    everything = read_all(list_refunds)
    capped = read_all(list_refunds, max_pages=2)
    old_year = read_all(lambda c: list_refunds(c, year=2025))
    rows = [("CASE-2602, first page", "CASE-2602", first), ("CASE-2618, first page", "CASE-2618", first),
            ("CASE-2618, bare list without a completeness field", "CASE-2618", bare),
            ("CASE-2618, budget of two pages", "CASE-2618", capped), ("CASE-2618, all pages", "CASE-2618", everything),
            ("CASE-2690, all pages", "CASE-2690", everything), ("CASE-2690, all pages of another year", "CASE-2690", old_year)]
    for name, case, env in rows:
        verdict, why = settle(case, env, need)
        print(f"{name}: {verdict} ({why}); may say no: {release('no', verdict)}")


if __name__ == "__main__":
    main()
