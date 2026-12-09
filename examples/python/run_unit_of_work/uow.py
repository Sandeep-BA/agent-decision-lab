"""Stage the writes of an agent run and commit them once. Author: Sandeep Belgavi.

Synthetic Belgavi's Book Store data in an in-memory SQLite database; no model is called. The
"plan" is the list of tool calls a model would make for a book return, replayed deterministically.
"""
from __future__ import annotations

import json
import sqlite3
from typing import Callable


class Conflict(Exception):
    pass


class Crash(Exception):
    pass


SCHEMA = """
create table book_case (id text primary key, approved_refund real, status text, note_count integer, version integer);
create table return_item (case_id text primary key, received integer);
create table stock (isbn text primary key, on_hand integer);
create table ledger (case_id text, amount real);
create table case_note (case_id text, body text);
"""


def new_db() -> sqlite3.Connection:
    db = sqlite3.connect(":memory:", isolation_level=None)
    db.executescript(SCHEMA)
    db.execute("insert into book_case values ('CASE-6201', 18.5, 'open', 0, 1)")
    db.execute("insert into return_item values ('CASE-6201', 0)")
    db.execute("insert into stock values ('978-0-00-000001-1', 4)")
    return db


def snapshot(db: sqlite3.Connection) -> dict:
    return {
        "case": db.execute("select approved_refund, status, note_count, version from book_case").fetchone(),
        "received": db.execute("select received from return_item").fetchone()[0],
        "on_hand": db.execute("select on_hand from stock").fetchone()[0],
        "ledger": db.execute("select amount from ledger").fetchall(),
        "notes": db.execute("select count(*) from case_note").fetchone()[0],
    }


class RunUnitOfWork:
    def __init__(self, db: sqlite3.Connection):
        self.db, self.read_versions, self.changes = db, {}, []

    def read_case(self, case_id: str) -> dict:
        row = self.db.execute(
            "select id, approved_refund, status, version from book_case where id = ?", (case_id,)).fetchone()
        self.read_versions[("book_case", case_id)] = row[3]
        return {"id": row[0], "approved_refund": row[1], "status": row[2]}

    def stage(self, sql: str, params: tuple) -> None:
        self.changes.append((sql, params))

    def commit(self) -> int:
        self.db.execute("BEGIN IMMEDIATE")
        try:
            for (table, key), seen in self.read_versions.items():
                now = self.db.execute(f"select version from {table} where id = ?", (key,)).fetchone()[0]
                if now != seen:
                    raise Conflict(f"{table} {key} changed: version {seen} -> {now}")
            for sql, params in self.changes:
                self.db.execute(sql, params)
            for table, key in self.read_versions:
                self.db.execute(f"update {table} set version = version + 1 where id = ?", (key,))
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
        return len(self.changes)


# The SQL for each tool is fixed by code. The model only supplies the case id (and, in a real
# system, amounts that code validates). Write 5 writes the whole case row read at the start.
def plan(case: dict) -> list[tuple[str, str, tuple]]:
    cid = case["id"]
    return [
        ("mark return received", "update return_item set received = 1 where case_id = ?", (cid,)),
        ("restock the copy", "update stock set on_hand = on_hand + 1 where isbn = '978-0-00-000001-1'", ()),
        ("credit the refund", "insert into ledger values (?, ?)", (cid, case["approved_refund"])),
        ("add a case note", "insert into case_note values (?, 'Return received; refund credited.')", (cid,)),
        ("close the case", "update book_case set approved_refund = ?, status = 'closed', note_count = 1 where id = ?",
         (case["approved_refund"], cid)),
    ]


Hook = Callable[[int, sqlite3.Connection], None]


def run_per_tool(db: sqlite3.Connection, crash_before: int = 0, before_write: Hook | None = None) -> int:
    """Each tool commits at once (autocommit). Returns the number of committed writes."""
    case = dict(zip(("id", "approved_refund", "status"),
                    db.execute("select id, approved_refund, status from book_case").fetchone()))
    done = 0
    for i, (_, sql, params) in enumerate(plan(case), start=1):
        if before_write:
            before_write(i, db)
        if i == crash_before:
            raise Crash(f"crash before write {i}; {done} writes already committed")
        db.execute(sql, params)
        if i == 5:
            db.execute("update book_case set version = version + 1 where id = ?", (case["id"],))
        done += 1
    return done


def run_staged(db: sqlite3.Connection, crash_before: int = 0, before_write: Hook | None = None) -> int:
    uow = RunUnitOfWork(db)
    case = uow.read_case("CASE-6201")
    for i, (_, sql, params) in enumerate(plan(case), start=1):
        if before_write:
            before_write(i, db)
        if i == crash_before:
            raise Crash(f"crash before staging write {i}; nothing written")
        uow.stage(sql, params)
    return uow.commit()


def run_staged_with_rerun(db: sqlite3.Connection, before_write: Hook | None = None, attempts: int = 2) -> dict:
    """Rerun from fresh reads on a conflict; never replay the stale staged statements."""
    conflicts = 0
    for attempt in range(1, attempts + 1):
        try:
            written = run_staged(db, before_write=before_write if attempt == 1 else None)
            return {"attempts": attempt, "conflicts": conflicts, "written": written}
        except Conflict:
            conflicts += 1
    return {"attempts": attempts, "conflicts": conflicts, "written": 0, "routed_to_review": True}


def geetha_edits_at(write_no: int) -> Hook:
    """Geetha lowers the approved refund to 12.00 just before the given write."""
    def hook(i: int, db: sqlite3.Connection) -> None:
        if i == write_no:
            db.execute("update book_case set approved_refund = 12.0, version = version + 1 where id = 'CASE-6201'")
    return hook


def demo() -> dict:
    out = {}
    db = new_db()
    run_per_tool(db, before_write=geetha_edits_at(3))
    s = snapshot(db)
    out["per_tool_with_edit"] = {"refund": s["ledger"][0][0], "approved_final": s["case"][0]}
    db = new_db()
    r = run_staged_with_rerun(db, before_write=geetha_edits_at(3))
    s = snapshot(db)
    out["staged_with_edit"] = {**r, "refund": s["ledger"][0][0], "approved_final": s["case"][0]}
    db = new_db()
    try:
        run_per_tool(db, crash_before=4)
    except Crash:
        pass
    s = snapshot(db)
    out["per_tool_crash_before_4"] = {"received": s["received"], "on_hand": s["on_hand"], "ledger_rows": len(s["ledger"]),
                                      "notes": s["notes"], "status": s["case"][1]}
    db = new_db()
    before = snapshot(db)
    try:
        run_staged(db, crash_before=4)
    except Crash:
        pass
    out["staged_crash_before_4"] = {"unchanged": snapshot(db) == before}
    return out


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
