"""Elapsed response time of a help-desk case, by three rules. Author: Sandeep Belgavi.

status    the clock stops while the status field says waiting_customer, whoever set it
evidence  the clock stops only from a question sent to the customer until the customer replies
wall      the clock never stops
"""
from __future__ import annotations

import random

RULES = ("status", "evidence", "wall")
TARGET = 480  # minutes


def ordered(events: list[dict]) -> list[dict]:
    """Sort by the time things happened and drop redelivered events."""
    unique = {e["id"]: e for e in events}
    return sorted(unique.values(), key=lambda e: (e["at"], e["id"]))


def elapsed(events: list[dict], rule: str, now: int) -> int:
    if rule not in RULES:
        raise ValueError("unknown rule " + repr(rule))
    running, paused, since, total = False, False, 0, 0
    for e in ordered(events):
        if e["at"] > now:
            break
        kind = e["type"]
        if running and not paused:
            total += e["at"] - since
        since = e["at"]
        if kind in ("opened", "reopened"):
            running, paused = True, False
        elif kind == "resolved":
            running = False
        elif rule == "status" and kind == "status_set":
            paused = e["status"] == "waiting_customer"
        elif rule == "evidence" and kind == "question_sent":
            paused = True
        elif rule == "evidence" and kind == "customer_replied":
            paused = False
    if running and not paused:
        total += now - since
    return total


def unsupported_pauses(events: list[dict]) -> list[str]:
    """Ids of status changes to waiting_customer with no open question behind them."""
    out, question = [], False
    for e in ordered(events):
        if e["type"] == "question_sent":
            question = True
        elif e["type"] == "customer_replied":
            question = False
        elif e["type"] == "status_set" and e["status"] == "waiting_customer" and not question:
            out.append(e["id"])
    return out


def make_case(rng: random.Random, number: int, habit: float) -> list[dict]:
    """One synthetic case. `habit` is the chance that the agent sets waiting_customer without asking anything."""
    events, at = [], 0

    def add(kind, **extra):
        events.append({"id": f"{number:04}-{len(events):02}", "at": at, "type": kind, **extra})

    add("opened")
    for _ in range(rng.randint(1, 3)):
        at += rng.randint(20, 160)
        if rng.random() < 0.6:
            add("question_sent", actor="refund-agent")
            add("status_set", status="waiting_customer", actor="refund-agent")
            at += rng.randint(30, 600)
            add("customer_replied")
            add("status_set", status="in_progress", actor="system")
        elif rng.random() < habit:
            add("status_set", status="waiting_customer", actor="refund-agent")
            at += rng.randint(30, 400)
            add("status_set", status="in_progress", actor="refund-agent")
    at += rng.randint(20, 200)
    add("resolved")
    return events


def report(cases: int, habit: float, seed: int = 22) -> dict:
    rng = random.Random(seed)
    late = dict.fromkeys(RULES, 0)
    hidden = flagged = 0
    for n in range(cases):
        ev = make_case(rng, n, habit)
        t = {r: elapsed(ev, r, 10**6) for r in RULES}
        for r in RULES:
            late[r] += t[r] > TARGET
        hidden += t["status"] <= TARGET < t["evidence"]
        flagged += bool(unsupported_pauses(ev))
    return {"late": late, "hidden": hidden, "flagged": flagged}


CASE_9421 = [
    {"id": "e1", "at": 0, "type": "opened"},
    {"id": "e2", "at": 60, "type": "question_sent", "actor": "refund-agent"},
    {"id": "e3", "at": 60, "type": "status_set", "status": "waiting_customer", "actor": "refund-agent"},
    {"id": "e4", "at": 180, "type": "customer_replied"},
    {"id": "e5", "at": 180, "type": "status_set", "status": "in_progress", "actor": "system"},
    {"id": "e6", "at": 240, "type": "status_set", "status": "waiting_customer", "actor": "refund-agent"},
    {"id": "e7", "at": 600, "type": "status_set", "status": "in_progress", "actor": "refund-agent"},
    {"id": "e8", "at": 660, "type": "resolved"},
]

if __name__ == "__main__":
    print("CASE-9421", {r: elapsed(CASE_9421, r, 660) for r in RULES}, "unsupported", unsupported_pauses(CASE_9421))
    for minute in (200, 300, 500, 600):
        print("  at minute", minute, {r: elapsed(CASE_9421, r, minute) for r in RULES})
    for habit in (0.0, 0.25, 0.5, 1.0):
        print("habit", habit, report(2000, habit))
