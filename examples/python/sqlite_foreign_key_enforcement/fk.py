"""SQLite foreign key enforcement, measured. Author: Sandeep Belgavi.

Every probe uses its own in-memory or temporary database with synthetic book-store rows.
Standard library only.
"""
from __future__ import annotations

import os
import sqlite3
import tempfile

SCHEMA = """
CREATE TABLE book_order (id INTEGER PRIMARY KEY, customer TEXT NOT NULL);
CREATE TABLE order_line (
  id INTEGER PRIMARY KEY,
  order_id INTEGER NOT NULL REFERENCES book_order(id) ON DELETE CASCADE,
  isbn TEXT NOT NULL
);
CREATE INDEX order_line_order_id ON order_line(order_id);
"""


def connect(path: str = ':memory:', **kwargs) -> sqlite3.Connection:
    con = sqlite3.connect(path, **kwargs)
    con.executescript(SCHEMA) if path == ':memory:' else None
    return con


def fk_state(con: sqlite3.Connection) -> int:
    return con.execute('PRAGMA foreign_keys').fetchone()[0]


def try_sql(con: sqlite3.Connection, sql: str, params=()) -> str:
    try:
        con.execute(sql, params)
        return 'ok'
    except sqlite3.IntegrityError as exc:
        return 'IntegrityError: ' + str(exc)


def default_is_off() -> dict:
    con = connect()
    state = fk_state(con)
    orphan = try_sql(con, "INSERT INTO order_line(id, order_id, isbn) VALUES (1, 999, '978-0-00-000001-1')")
    con.execute("INSERT INTO book_order VALUES (7, 'Jenya')")
    con.execute("INSERT INTO order_line VALUES (2, 7, '978-0-00-000002-8')")
    con.execute('DELETE FROM book_order WHERE id = 7')
    left = con.execute('SELECT COUNT(*) FROM order_line WHERE order_id = 7').fetchone()[0]
    return {'pragma_foreign_keys': state, 'orphan_insert': orphan, 'lines_left_after_parent_delete': left}


def enabled() -> dict:
    con = connect()
    con.execute('PRAGMA foreign_keys = ON')
    state = fk_state(con)
    orphan = try_sql(con, "INSERT INTO order_line(id, order_id, isbn) VALUES (1, 999, '978-0-00-000001-1')")
    con.execute("INSERT INTO book_order VALUES (7, 'Jenya')")
    con.execute("INSERT INTO order_line VALUES (2, 7, '978-0-00-000002-8')")
    con.execute('DELETE FROM book_order WHERE id = 7')
    left = con.execute('SELECT COUNT(*) FROM order_line WHERE order_id = 7').fetchone()[0]
    return {'pragma_foreign_keys': state, 'orphan_insert': orphan, 'lines_left_after_parent_delete': left}


def pragma_inside_transaction() -> dict:
    con = connect(isolation_level=None)
    con.execute('BEGIN')
    con.execute('PRAGMA foreign_keys = ON')
    inside = fk_state(con)
    orphan = try_sql(con, "INSERT INTO order_line(id, order_id, isbn) VALUES (1, 999, 'x')")
    con.execute('COMMIT')
    after = fk_state(con)
    return {'state_after_pragma_in_transaction': inside, 'orphan_insert': orphan, 'state_after_commit': after}


def python_autocommit_false() -> dict:
    """Python 3.12+: autocommit=False keeps a transaction open, so the pragma is ignored."""
    con = sqlite3.connect(':memory:', autocommit=False)
    con.executescript(SCHEMA)
    con.execute('PRAGMA foreign_keys = ON')
    ignored = fk_state(con)
    con.commit()
    con2 = sqlite3.connect(':memory:', autocommit=True)
    con2.execute('PRAGMA foreign_keys = ON')
    return {'autocommit_false_state': ignored, 'in_transaction': con.in_transaction, 'autocommit_true_state': fk_state(con2)}


def per_connection() -> dict:
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    try:
        a = sqlite3.connect(path)
        a.executescript(SCHEMA)
        a.execute('PRAGMA foreign_keys = ON')
        b = sqlite3.connect(path)
        orphan_b = try_sql(b, "INSERT INTO order_line(id, order_id, isbn) VALUES (5, 999, 'x')")
        b.commit()
        result = {'connection_a': fk_state(a), 'connection_b': fk_state(b), 'orphan_insert_via_b': orphan_b}
        a.close(); b.close()
        return result
    finally:
        os.remove(path)


def check_existing_orphans() -> dict:
    con = connect()
    con.execute("INSERT INTO book_order VALUES (1, 'Geetha')")
    con.executemany('INSERT INTO order_line VALUES (?, ?, ?)', [(1, 1, 'a'), (2, 2, 'b'), (3, 3, 'c'), (4, 3, 'd')])
    con.commit()
    con.execute('PRAGMA foreign_keys = ON')
    still_there = con.execute('SELECT COUNT(*) FROM order_line').fetchone()[0]
    rows = con.execute('PRAGMA foreign_key_check').fetchall()
    update_orphan = try_sql(con, "UPDATE order_line SET isbn = 'd2' WHERE id = 4")
    update_key = try_sql(con, 'UPDATE order_line SET order_id = 3 WHERE id = 1')
    return {'rows_after_enabling': still_there,
            'foreign_key_check': [list(r) for r in rows],
            'update_non_key_column_of_orphan': update_orphan,
            'update_key_to_missing_parent': update_key}


def deferred() -> dict:
    con = sqlite3.connect(':memory:', isolation_level=None)
    con.executescript("""
    CREATE TABLE book_order (id INTEGER PRIMARY KEY);
    CREATE TABLE order_line (id INTEGER PRIMARY KEY,
      order_id INTEGER REFERENCES book_order(id) DEFERRABLE INITIALLY DEFERRED);
    PRAGMA foreign_keys = ON;
    """)
    con.execute('BEGIN')
    child_first = try_sql(con, 'INSERT INTO order_line VALUES (1, 10)')
    con.execute('INSERT INTO book_order VALUES (10)')
    commit_ok = try_sql(con, 'COMMIT')
    con.execute('BEGIN')
    con.execute('INSERT INTO order_line VALUES (2, 11)')
    commit_bad = try_sql(con, 'COMMIT')
    still_open = con.in_transaction
    if still_open:
        con.execute('ROLLBACK')
    return {'child_before_parent_in_transaction': child_first, 'commit_with_parent_added': commit_ok,
            'commit_with_missing_parent': commit_bad, 'transaction_still_open_after_failed_commit': still_open}


def run_all() -> dict:
    return {'sqlite_version': sqlite3.sqlite_version,
            'default_is_off': default_is_off(),
            'enabled': enabled(),
            'pragma_inside_transaction': pragma_inside_transaction(),
            'python_autocommit_false': python_autocommit_false(),
            'per_connection': per_connection(),
            'check_existing_orphans': check_existing_orphans(),
            'deferred': deferred()}
