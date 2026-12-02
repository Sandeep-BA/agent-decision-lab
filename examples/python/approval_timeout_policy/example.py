"""Author: Sandeep Belgavi.

Approval deadlines with explicit, per-risk-class timeout outcomes. Every event (a person's
answer or a timer sweep) is one conditional UPDATE on the approval row, so exactly one event
wins at the deadline, a late answer cannot override a timeout, and a delayed sweep does not
grant fresh time. Action intents are written to an outbox in the same transaction.
Uses SQLite from the standard library as a stand-in for your database; times are minutes after
09:00 on a simulated clock that stands in for the trusted database clock. Synthetic data only.
"""
import argparse
import json
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).parent

# Timeout policy per risk class: first deadline, and what happens when it passes.
POLICY = {
    "low": {"deadline": 60, "on_timeout": "applied"},       # apply, then review within a day
    "medium": {"deadline": 120, "on_timeout": "escalated", "escalation": 60, "final": "denied"},
    "high": {"deadline": 240, "on_timeout": "expired"},
}
# Who may answer at each stage. Escalation adds a second approver; the first stays eligible.
APPROVERS = {"pending": {"reviewer_a"}, "escalated": {"reviewer_a", "reviewer_b"}}
OPEN = ("pending", "escalated")

SCHEMA = """
CREATE TABLE approvals (
  id TEXT PRIMARY KEY, risk_class TEXT NOT NULL, state TEXT NOT NULL,
  deadline INTEGER NOT NULL, version INTEGER NOT NULL DEFAULT 1,
  decided_by TEXT, decided_at INTEGER);
CREATE TABLE outbox (approval_id TEXT PRIMARY KEY, kind TEXT NOT NULL, created_at INTEGER NOT NULL);
CREATE TABLE audit (approval_id TEXT, at INTEGER, event TEXT, result TEXT);
"""


def hhmm(minutes):
    return f"{9 + minutes // 60:02d}:{minutes % 60:02d}"


class Desk:
    def __init__(self):
        self.db = sqlite3.connect(":memory:", isolation_level=None)
        self.db.executescript(SCHEMA)

    def raise_request(self, rid, risk_class, now=0):
        self.db.execute("INSERT INTO approvals (id, risk_class, state, deadline) VALUES (?, ?, 'pending', ?)",
                        (rid, risk_class, now + POLICY[risk_class]["deadline"]))

    def row(self, rid):
        cur = self.db.execute("SELECT state, deadline, version, decided_by, decided_at FROM approvals WHERE id = ?", (rid,))
        return dict(zip(("state", "deadline", "version", "decided_by", "decided_at"), cur.fetchone()))

    def _audit(self, rid, now, event, result):
        self.db.execute("INSERT INTO audit VALUES (?, ?, ?, ?)", (rid, now, event, result))

    def answer(self, rid, approver, decision, now, expected_version):
        """A person approves or denies. Valid only while open, strictly before the deadline,
        for the proposal version the approver saw, and by an approver allowed at this stage."""
        new_state = {"approve": "approved", "deny": "denied"}[decision]
        self.db.execute("BEGIN IMMEDIATE")  # stands in for SELECT ... FOR UPDATE on the row
        try:
            state = self.row(rid)["state"]
            allowed = approver in APPROVERS.get(state, set())
            n = self.db.execute(
                "UPDATE approvals SET state = ?, decided_by = ?, decided_at = ?, version = version + 1 "
                "WHERE id = ? AND state IN ('pending', 'escalated') AND deadline > ? AND version = ? AND ?",
                (new_state, approver, now, rid, now, expected_version, allowed)).rowcount
            if n == 1 and new_state == "approved":
                self.db.execute("INSERT INTO outbox VALUES (?, 'execute', ?)", (rid, now))
            # The losing event is stored as an audit fact, never acted on.
            self._audit(rid, now, f"{decision} by {approver}", "applied" if n == 1 else f"ignored ({self.row(rid)['state']})")
            self.db.execute("COMMIT")
            return n == 1
        except Exception:
            self.db.execute("ROLLBACK")
            raise

    def sweep(self, now):
        """Timer sweep: move every request whose deadline has passed (deadline <= now). Repeats
        until nothing is due, so a late sweep closes an already-expired escalation stage too."""
        moved = []
        while True:
            self.db.execute("BEGIN IMMEDIATE")
            due = self.db.execute("SELECT id, risk_class, state, deadline FROM approvals "
                                  "WHERE state IN ('pending', 'escalated') AND deadline <= ? ORDER BY id", (now,)).fetchall()
            for rid, rc, state, deadline in due:
                p = POLICY[rc]
                if state == "pending":
                    new = p["on_timeout"]
                    new_deadline = deadline + p.get("escalation", 0) if new == "escalated" else deadline
                else:
                    new, new_deadline = p["final"], deadline
                n = self.db.execute("UPDATE approvals SET state = ?, deadline = ?, decided_at = ?, version = version + 1 "
                                    "WHERE id = ? AND state = ? AND deadline <= ?",
                                    (new, new_deadline, now, rid, state, now)).rowcount
                if n == 1:
                    if new == "applied":
                        self.db.execute("INSERT INTO outbox VALUES (?, 'execute_then_review', ?)", (rid, now))
                    self._audit(rid, now, "timer", new)
                    moved.append((rid, new))
            self.db.execute("COMMIT")
            if not due:
                return moved

    def outcomes(self):
        cur = self.db.execute("SELECT id, state, decided_by, decided_at FROM approvals ORDER BY id")
        return {r[0]: {"state": r[1], "decided_by": r[2], "at": hhmm(r[3]) if r[3] is not None else None} for r in cur}

    def outbox(self):
        return {r[0]: r[1] for r in self.db.execute("SELECT approval_id, kind FROM outbox ORDER BY 1")}


def replay(scenario):
    """Run a fixture: requests raised at 09:00, then events in time order."""
    desk = Desk()
    for rid, rc in scenario["requests"].items():
        desk.raise_request(rid, rc)
    results = []
    for ev in sorted(scenario["events"], key=lambda e: e["at"]):
        if ev["type"] == "sweep":
            results.append({"at": hhmm(ev["at"]), "sweep": desk.sweep(ev["at"])})
        else:
            version = ev.get("version", desk.row(ev["id"])["version"])
            ok = desk.answer(ev["id"], ev["by"], ev["type"], ev["at"], version)
            results.append({"at": hhmm(ev["at"]), "id": ev["id"], "event": f"{ev['type']} by {ev['by']}", "won": ok})
    counts = {}
    for o in desk.outcomes().values():
        counts[o["state"]] = counts.get(o["state"], 0) + 1
    return {"outcomes": desk.outcomes(), "counts": dict(sorted(counts.items())), "outbox": desk.outbox(), "events": results}


def load_fixtures():
    return json.loads((HERE / "fixtures.json").read_text(encoding="utf-8"))["scenarios"]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Approval deadlines with per-class timeout outcomes (synthetic).")
    ap.add_argument("--write", action="store_true", help="refresh expected.json")
    a = ap.parse_args(argv)
    out = {name: replay(s) for name, s in load_fixtures().items()}
    text = json.dumps(out, indent=2) + "\n"
    if a.write:
        (HERE / "expected.json").write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
