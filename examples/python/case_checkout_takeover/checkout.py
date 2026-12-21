"""A person and an agent on the same help-desk case: check-out leases, takeover and fenced writes.

Author: Sandeep Belgavi. Original teaching example for aicassindra.com.

Three ownership policies are compared on one timeline (whole minutes):

* start_check - the agent checks once, at the start, that no person holds the case; writes are not rechecked.
* lease       - the holder name and a lease are checked on every write; agent instances share one name.
* fenced      - every check-out increments an epoch; a write must carry the current epoch and a live lease.

`simulate` is a pure function (the interactive lab is a port of it). `Store` implements the fenced
policy in SQLite with one conditional UPDATE per write; the tests check that both agree.
Standard library only. No model, network or credentials.
"""
from __future__ import annotations

import sqlite3

AGENT = "refund-agent"  # one name shared by every agent instance, as many deployments do
PERSON = "Geetha"
DEFAULTS = dict(policy="fenced", lease=10, model=6, pause=0, person_at=4, person_idle=30, agent2_at=-1, renew=True)
POLICIES = ("start_check", "lease", "fenced")


def _validate(p):
    for k in ("lease", "model", "pause", "person_at", "person_idle", "agent2_at"):
        v = p[k]
        if not isinstance(v, int) or isinstance(v, bool) or v < (-1 if k in ("person_at", "agent2_at") else 0) or v > 240:
            raise ValueError(f"{k} must be a whole number of minutes from {-1 if k in ('person_at', 'agent2_at') else 0} to 240")
    if p["lease"] < 1 or p["model"] < 1 or p["person_idle"] < 1:
        raise ValueError("lease, model and person_idle must be at least 1 minute")
    if not isinstance(p["renew"], bool):
        raise ValueError("renew must be true or false")
    if p["policy"] not in POLICIES:
        raise ValueError("policy must be one of " + ", ".join(POLICIES))


def renewals(start, p):
    """An agent renews every half lease while its model call runs; a pause after the call stops renewals."""
    if not p["renew"]:
        return []
    step = max(1, p["lease"] // 2)
    return [start + k for k in range(step, p["model"], step)]


def plan(p):
    """The actions on the timeline, in the order they run. Ties keep this order."""
    acts = [(0, 0, "agent1", "checkout")]
    acts += [(t, 6, "agent1", "renew") for t in renewals(0, p)]
    acts.append((p["model"] + p["pause"], 1, "agent1", "write"))
    if p["person_at"] >= 0:
        acts += [(p["person_at"], 2, "person", "checkout"), (p["person_at"] + 1, 3, "person", "write")]
    if p["agent2_at"] >= 0:
        acts += [(p["agent2_at"], 4, "agent2", "checkout"), (p["agent2_at"] + p["model"], 5, "agent2", "write")]
        acts += [(t, 7, "agent2", "renew") for t in renewals(p["agent2_at"], p)]
    return sorted(acts)


def simulate(**overrides):
    p = {**DEFAULTS, **overrides}
    _validate(p)
    pol = p["policy"]
    owner = {"kind": "none", "name": None, "epoch": 0, "until": None}
    held = {}  # actor -> epoch it received at check-out (None if refused)
    since = {}  # actor -> minute of its successful check-out
    trace, writes = [], []
    person_wrote_at = None

    def name(actor):
        return PERSON if actor == "person" else AGENT

    for t, _, actor, act in plan(p):
        if act == "checkout":
            free = owner["kind"] == "none" or (owner["until"] is not None and t >= owner["until"])
            if pol == "start_check":
                ok = actor == "person" or owner["kind"] != "person"
                reason = "no person holds the case" if ok else "a person holds the case"
            elif actor == "person":
                ok = owner["kind"] != "person" or free
                reason = "takeover from the agent" if owner["kind"] == "agent" and not free else ("case is free" if ok else "another person holds it")
            else:
                ok = free
                reason = "case is free" if ok else f"held by {owner['name']} until minute {owner['until']}"
            if ok:
                owner = {"kind": "person" if actor == "person" else "agent", "name": name(actor), "epoch": owner["epoch"] + 1,
                         "until": t + (p["person_idle"] if actor == "person" else p["lease"])}
                held[actor] = owner["epoch"]
                since[actor] = t
            else:
                held[actor] = None
            trace.append({"minute": t, "actor": actor, "action": "check-out", "accepted": ok,
                          "detail": f"{reason}; epoch {owner['epoch']}, holder {owner['name']}, lease to minute {owner['until']}"})
            continue
        mine = held.get(actor)
        if act == "renew":
            ok = (mine is not None and pol != "start_check" and owner["name"] == name(actor) and t < owner["until"]
                  and (pol != "fenced" or mine == owner["epoch"]))
            if ok:
                owner["until"] = t + p["lease"]
            trace.append({"minute": t, "actor": actor, "action": "renew", "accepted": ok,
                          "detail": (f"lease to minute {owner['until']}" if ok else "not renewed: not the live holder")
                          + f"; writer epoch {mine}, current epoch {owner['epoch']}"})
            continue
        # write
        if mine is None:
            ok, reason = False, "never checked out"
        elif pol == "start_check":
            ok, reason = True, "checked at the start only"
        elif owner["name"] != name(actor):
            ok, reason = False, f"holder is now {owner['name']}"
        elif t >= owner["until"]:
            ok, reason = False, f"lease ended at minute {owner['until']}"
        elif pol == "fenced" and mine != owner["epoch"]:
            ok, reason = False, f"epoch {mine} is stale, current {owner['epoch']}"
        else:
            ok, reason = True, "holder and lease match" + (" and epoch matches" if pol == "fenced" else "")
        stale = ok and mine != owner["epoch"]
        # An agent overwrites the person when it writes work it began before the person's edit.
        overwrote = ok and actor != "person" and person_wrote_at is not None and since[actor] < person_wrote_at
        if ok and actor == "person":
            person_wrote_at = t
        writes.append({"minute": t, "actor": actor, "epoch": mine, "accepted": ok, "stale": stale, "overwrote_person": overwrote})
        trace.append({"minute": t, "actor": actor, "action": "write", "accepted": ok,
                      "detail": f"{reason}; writer epoch {mine}, current epoch {owner['epoch']}"})
    stale = sum(w["stale"] for w in writes)
    over = sum(w["overwrote_person"] for w in writes)
    return {"inputs": p, "trace": trace, "writes": writes, "accepted": sum(w["accepted"] for w in writes),
            "rejected": sum(not w["accepted"] for w in writes), "stale_accepted": stale, "person_overwritten": over,
            "final_epoch": owner["epoch"], "bad": bool(stale or over)}


class Store:
    """The fenced policy in SQLite: one conditional UPDATE decides each check-out and each write."""

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.executescript("""
            CREATE TABLE case_owner (case_id TEXT PRIMARY KEY, kind TEXT NOT NULL, holder TEXT, epoch INTEGER NOT NULL,
                                     lease_until INTEGER);
            CREATE TABLE case_note (case_id TEXT NOT NULL, minute INTEGER NOT NULL, author TEXT NOT NULL, epoch INTEGER NOT NULL);
            INSERT INTO case_owner VALUES ('CASE-9101', 'none', NULL, 0, NULL);
        """)

    def checkout(self, actor, minute, lease):
        kind = "person" if actor == PERSON else "agent"
        # A person may take a case from an agent at any time; anyone may take a free or expired case.
        cur = self.db.execute("""
            UPDATE case_owner SET kind = ?, holder = ?, epoch = epoch + 1, lease_until = ?
            WHERE case_id = 'CASE-9101'
              AND (kind = 'none' OR ? >= lease_until OR (? = 'person' AND kind = 'agent'))""",
                              (kind, actor, minute + lease, minute, kind))
        if cur.rowcount != 1:
            return None
        return self.db.execute("SELECT epoch FROM case_owner WHERE case_id = 'CASE-9101'").fetchone()[0]

    def renew(self, actor, epoch, minute, lease):
        cur = self.db.execute("""
            UPDATE case_owner SET lease_until = ? WHERE case_id = 'CASE-9101' AND holder = ? AND epoch = ? AND ? < lease_until""",
                              (minute + lease, actor, epoch, minute))
        return cur.rowcount == 1

    def write(self, actor, epoch, minute):
        self.db.execute("BEGIN IMMEDIATE")
        ok = self.db.execute("""
            SELECT 1 FROM case_owner WHERE case_id = 'CASE-9101' AND holder = ? AND epoch = ? AND ? < lease_until""",
                             (actor, epoch, minute)).fetchone() is not None
        if ok:
            self.db.execute("INSERT INTO case_note VALUES ('CASE-9101', ?, ?, ?)", (minute, actor, epoch))
        self.db.execute("COMMIT")
        return ok

    def notes(self):
        return self.db.execute("SELECT minute, author, epoch FROM case_note ORDER BY minute").fetchall()


def run_store(**overrides):
    """Replay the timeline of `simulate` against the SQLite store (fenced policy)."""
    p = {**DEFAULTS, **overrides, "policy": "fenced"}
    _validate(p)
    s, held, out = Store(), {}, []
    for t, _, actor, act in plan(p):
        who = PERSON if actor == "person" else AGENT
        if act == "checkout":
            held[actor] = s.checkout(who, t, p["person_idle"] if actor == "person" else p["lease"])
        elif act == "renew":
            if held.get(actor) is not None:
                s.renew(who, held[actor], t, p["lease"])
        else:
            out.append(held.get(actor) is not None and s.write(who, held[actor], t))
    notes = s.notes()
    s.db.close()
    return out, notes


SCENARIOS = {
    "person takes over during the model call": {},
    "agent paused past its lease, second instance took the case": {"person_at": -1, "pause": 12, "agent2_at": 16},
    "agent finishes before the person arrives": {"person_at": 8},
    "lease shorter than the model call, no renewal": {"person_at": -1, "lease": 4, "renew": False},
    "lease shorter than the model call, renewed": {"person_at": -1, "lease": 4},
}


def main():
    for title, o in SCENARIOS.items():
        print(title)
        for pol in POLICIES:
            r = simulate(policy=pol, **o)
            print(f"  {pol:<12} accepted {r['accepted']} rejected {r['rejected']}  stale accepted {r['stale_accepted']}  "
                  f"person overwritten {r['person_overwritten']}{'  <- problem' if r['bad'] else ''}")
    print("SQLite store, first scenario:", run_store())


if __name__ == "__main__":
    main()
