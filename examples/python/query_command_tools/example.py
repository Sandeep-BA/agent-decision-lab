"""Author: Sandeep Belgavi. Original synthetic example; no model or service is contacted.

One tool that both checks and reserves (a mixed tool) against a split design: a
read-only query and a command keyed by the customer's request. Each scenario replays
a sequence of tool calls the way a model and a tool host really produce them:
retries after a client timeout, duplicate parallel calls, availability checks made
while planning, and a host-side result cache.
"""
import json
from pathlib import Path


class Store:
    def __init__(self, copies):
        self.copies = copies
        self.reservations = []          # (request_id, customer)
        self.keys = {}                  # idempotency key -> reservation index

    # ---- mixed tool: check_and_reserve ----
    def check_and_reserve(self, request_id, customer):
        if self.copies == 0:
            return {"reserved": False, "available": 0}
        self.copies -= 1
        self.reservations.append((request_id, customer))
        return {"reserved": True, "available": self.copies}

    # ---- split tools ----
    def get_availability(self):
        return {"available": self.copies}

    def reserve_copy(self, request_id, customer):
        if request_id in self.keys:                       # same request: replay the first outcome
            return {"reserved": True, "replayed": True}
        if self.copies == 0:
            return {"reserved": False}
        self.copies -= 1
        self.reservations.append((request_id, customer))
        self.keys[request_id] = len(self.reservations) - 1
        return {"reserved": True, "replayed": False}


def run(design, scenario, copies=3):
    """scenario: list of steps (kind, request_id, customer). kinds: plan_check, decide, retry, duplicate, cached."""
    s = Store(copies)
    cache = {}
    calls = 0
    for kind, rid, who in scenario:
        if design == "mixed":
            if kind == "cached":                           # host caches by tool name and arguments
                key = ("check_and_reserve", rid)
                if key in cache:
                    continue
                cache[key] = s.check_and_reserve(rid, who)
                calls += 1
            else:                                          # plan_check, decide, retry, duplicate all hit the same tool
                s.check_and_reserve(rid, who)
                calls += 1
        else:
            if kind in ("plan_check", "cached"):
                s.get_availability()
                calls += 1
            else:                                          # decide, retry, duplicate are the command with the request key
                s.reserve_copy(rid, who)
                calls += 1
    per = {}
    for rid, who in s.reservations:
        per[who] = per.get(who, 0) + 1
    return {"tool_calls": calls, "copies_reserved": len(s.reservations), "left_on_shelf": s.copies,
            "reserved_per_customer": dict(sorted(per.items()))}


def scenarios():
    return json.loads((Path(__file__).parent / "fixtures.json").read_text(encoding="utf-8"))["scenarios"]


def main():
    out = {}
    for name, steps in scenarios().items():
        out[name] = {d: run(d, steps) for d in ("mixed", "split")}
    print(json.dumps(out, indent=2))
    return out


if __name__ == "__main__":
    main()
