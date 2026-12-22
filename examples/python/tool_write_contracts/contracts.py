"""Five write contracts for one numeric field, under retries and concurrent writers. Author: Sandeep Belgavi.

A help-desk agent and a person both extend the return window of one case. The agent may deliver its
write twice. `simulate` is a pure model; `Store` runs the same rules in SQLite.
"""
from __future__ import annotations

import sqlite3

CONTRACTS = ("set", "add", "add_once", "set_if", "set_if_once")
DEFAULTS = dict(contract="set", start=30, agent_days=7, person_days=14, agent_read=0, agent_write=2,
                first_arrives=True, retry=8, person_read=4, person_write=5, on_conflict="stop")


def validate(p: dict) -> None:
    if p["contract"] not in CONTRACTS:
        raise ValueError("contract must be one of " + ", ".join(CONTRACTS))
    if p["on_conflict"] not in ("stop", "reread"):
        raise ValueError("on_conflict must be stop or reread")
    if not isinstance(p["first_arrives"], bool):
        raise ValueError("first_arrives must be true or false")
    for k, lo, hi in (("start", 0, 365), ("agent_days", 1, 90), ("person_days", 1, 90), ("agent_read", 0, 100),
                      ("agent_write", 0, 100), ("retry", -1, 100), ("person_read", -1, 100), ("person_write", -1, 100)):
        if isinstance(p[k], bool) or not isinstance(p[k], int) or not lo <= p[k] <= hi:
            raise ValueError(f"{k} must be an integer from {lo} to {hi}")
    if p["agent_write"] <= p["agent_read"]:
        raise ValueError("agent_write must be after agent_read")
    if p["retry"] >= 0 and p["retry"] <= p["agent_write"]:
        raise ValueError("retry must be after agent_write")
    if (p["person_read"] < 0) != (p["person_write"] < 0) or (p["person_write"] >= 0 and p["person_write"] <= p["person_read"]):
        raise ValueError("person_write must be after person_read, or both must be -1")


class Memory:
    """The store as plain Python: value, version and the answers given to known request ids."""

    def __init__(self, start: int):
        self.value, self.version, self.seen = start, 1, {}

    def read(self) -> tuple[int, int]:
        return self.value, self.version

    def write(self, contract: str, request: str, target: int, delta: int, expected: int) -> str:
        if contract.endswith("_once") and request in self.seen:
            return "replayed"
        if contract.startswith("set_if") and expected != self.version:
            return "conflict"
        self.value = self.value + delta if contract.startswith("add") else target
        self.version += 1
        if contract.endswith("_once"):
            self.seen[request] = self.version
        return "applied"

    def close(self) -> None:
        pass


class Store:
    """The same rules in SQLite; every write is one transaction."""

    def __init__(self, start: int):
        self.db = sqlite3.connect(":memory:", isolation_level=None)
        self.db.execute("CREATE TABLE return_window(case_id TEXT PRIMARY KEY, days INTEGER, version INTEGER)")
        self.db.execute("CREATE TABLE write_request(request_id TEXT PRIMARY KEY, version INTEGER)")
        self.db.execute("INSERT INTO return_window VALUES ('CASE-9410', ?, 1)", (start,))

    def read(self) -> tuple[int, int]:
        return self.db.execute("SELECT days, version FROM return_window WHERE case_id = 'CASE-9410'").fetchone()

    def write(self, contract: str, request: str, target: int, delta: int, expected: int) -> str:
        once, conditional = contract.endswith("_once"), contract.startswith("set_if")
        self.db.execute("BEGIN IMMEDIATE")
        if once and self.db.execute("SELECT 1 FROM write_request WHERE request_id = ?", (request,)).fetchone():
            self.db.execute("COMMIT")
            return "replayed"
        change = "days + :delta" if contract.startswith("add") else ":target"
        done = self.db.execute(
            f"UPDATE return_window SET days = {change}, version = version + 1"
            " WHERE case_id = 'CASE-9410' AND (:any OR version = :expected)",
            {"delta": delta, "target": target, "any": not conditional, "expected": expected}).rowcount
        if done and once:
            self.db.execute("INSERT INTO write_request SELECT ?, version FROM return_window", (request,))
        self.db.execute("COMMIT")
        return "applied" if done else "conflict"

    def close(self) -> None:
        self.db.close()


def simulate(store=Memory, **over) -> dict:
    p = {**DEFAULTS, **over}
    validate(p)
    s = store(p["start"])
    # At the same minute: reads first, then the agent's first delivery, the person, the agent's retry.
    plan = [(p["agent_read"], 0, "agent", "read")]
    plan.append((p["agent_write"], 2, "agent", "write" if p["first_arrives"] else "lost"))
    if p["retry"] >= 0:
        plan.append((p["retry"], 4, "agent", "retry"))
    if p["person_write"] >= 0:
        plan += [(p["person_read"], 1, "person", "read"), (p["person_write"], 3, "person", "write")]
    seen, steps, applied, last = {}, [], {"agent": 0, "person": 0}, {}
    for minute, _, who, act in sorted(plan):
        if act == "read":
            seen[who] = s.read()
            steps.append((minute, who, "read", "ok", *s.read()))
            continue
        if act == "lost":
            steps.append((minute, who, "write", "never arrived", *s.read()))
            continue
        days, version = seen[who]
        delta = p[who + "_days"]
        answer = s.write(p["contract"], who + "-1", days + delta, delta, version)
        steps.append((minute, who, act, answer, *s.read()))
        if answer == "conflict" and p["on_conflict"] == "reread":
            days, version = s.read()
            answer = s.write(p["contract"], who + "-1", days + delta, delta, version)
            steps.append((minute, who, "reread and write", answer, *s.read()))
        applied[who] += answer == "applied"
        last[who] = answer
    final = s.read()[0]
    s.close()
    asked = {"agent": p["first_arrives"] or p["retry"] >= 0, "person": p["person_write"] >= 0}
    wanted = p["start"] + sum(p[w + "_days"] for w in asked if asked[w])
    refused = [w for w in asked if asked[w] and applied[w] == 0 and last.get(w) == "conflict"]
    unclear = [w for w in asked if applied[w] and last.get(w) == "conflict"]
    told = p["start"] + sum(p[w + "_days"] for w in asked if asked[w] and w not in refused)
    if max(applied.values()) > 1 and final > wanted:
        outcome = "applied_twice"
    elif final < told:
        outcome = "update_lost"
    elif refused:
        outcome = "refused_and_reported"
    else:
        outcome = "correct"
    return {"final": final, "wanted": wanted, "outcome": outcome, "applied": applied, "unclear": unclear, "steps": steps}


SCENARIOS = {
    "reply lost, retry at once": dict(retry=3, person_read=-1, person_write=-1),
    "request lost, retry": dict(first_arrives=False, retry=3, person_read=-1, person_write=-1),
    "retry after a newer write": dict(),
    "both read, then both write": dict(retry=-1, person_read=1, person_write=3),
    "both read, both write, retry": dict(retry=8, person_read=1, person_write=3),
}

if __name__ == "__main__":
    for mode in ("stop", "reread"):
        print(f"on conflict: {mode}")
        for name, over in SCENARIOS.items():
            cells = []
            for c in CONTRACTS:
                r = simulate(contract=c, on_conflict=mode, **over)
                cells.append(f"{c}={r['final']}/{r['wanted']} {r['outcome']}{' (unclear: ' + ','.join(r['unclear']) + ')' if r['unclear'] else ''}")
            print(f"  {name}: " + "; ".join(cells))
