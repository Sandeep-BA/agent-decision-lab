"""Database constraints as the last guard for agent writes, and the typed errors an agent gets back.

Author: Sandeep Belgavi. Companion to the aicassindra.com guide on letting the database refuse an agent write.

A SQLite schema for Belgavi's Book Store returns declares the invariants itself: a returned quantity is positive,
a return cannot exceed what was ordered on that line (trigger), one open return per order line (partial unique
index), refunds on a line never add up to more than was paid for it (trigger), and every return
belongs to an existing line (foreign key). The tool layer maps each violation to a stable error code with a
retryable flag and a hint, so the agent can revise its proposal instead of retrying blindly or seeing a raw
driver message. Synthetic data; standard library only.
"""
from __future__ import annotations

import argparse
import json
import sqlite3

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE order_line (
  line_id   TEXT PRIMARY KEY,
  sku       TEXT NOT NULL,
  qty       INTEGER NOT NULL CHECK (qty > 0),
  paid_cents INTEGER NOT NULL CHECK (paid_cents >= 0)
);
CREATE TABLE book_return (
  return_id    TEXT PRIMARY KEY,
  line_id      TEXT NOT NULL REFERENCES order_line(line_id),
  qty          INTEGER NOT NULL CONSTRAINT ck_return_qty_positive CHECK (qty > 0),
  refund_cents INTEGER NOT NULL CONSTRAINT ck_refund_nonnegative CHECK (refund_cents >= 0),
  status       TEXT NOT NULL CONSTRAINT ck_return_status CHECK (status IN ('open', 'refunded', 'rejected'))
);
CREATE UNIQUE INDEX ux_one_open_return_per_line ON book_return(line_id) WHERE status = 'open';
CREATE TRIGGER tr_return_qty_within_order BEFORE INSERT ON book_return
WHEN NEW.qty + COALESCE((SELECT SUM(qty) FROM book_return WHERE line_id = NEW.line_id AND status != 'rejected'), 0)
     > (SELECT qty FROM order_line WHERE line_id = NEW.line_id)
BEGIN
  SELECT RAISE(ABORT, 'tr_return_qty_within_order');
END;
CREATE TRIGGER tr_refund_within_paid BEFORE INSERT ON book_return
WHEN NEW.refund_cents + COALESCE((SELECT SUM(refund_cents) FROM book_return WHERE line_id = NEW.line_id AND status != 'rejected'), 0)
     > (SELECT paid_cents FROM order_line WHERE line_id = NEW.line_id)
BEGIN
  SELECT RAISE(ABORT, 'tr_refund_within_paid');
END;
"""

# Constraint name -> (stable code, retryable, hint for the agent). The agent never sees the raw driver text.
CONTRACT = {
    'ck_return_qty_positive': ('RETURN_QTY_NOT_POSITIVE', False, 'Propose at least one copy.'),
    'tr_return_qty_within_order': ('RETURN_EXCEEDS_ORDERED', False, 'Read the line and the earlier returns, then propose at most the remaining quantity.'),
    # SQLite names the columns of a failed unique index, not the index: 'UNIQUE constraint failed: book_return.line_id'.
    'UNIQUE constraint failed: book_return.line_id': ('OPEN_RETURN_EXISTS', False, 'Update or close the open return for this line instead of opening another.'),
    'tr_refund_within_paid': ('REFUND_EXCEEDS_PAID', False, 'Ask the refund calculator for the amount; do not compute it.'),
    'ck_refund_nonnegative': ('REFUND_NEGATIVE', False, 'Ask the refund calculator for the amount.'),
    'ck_return_status': ('UNKNOWN_STATUS', False, 'Use open, refunded or rejected.'),
    'FOREIGN KEY': ('UNKNOWN_ORDER_LINE', False, 'Look the line up by order before proposing a return.'),
    'database is locked': ('STORE_BUSY', True, 'Retry the same proposal with the same return_id after a short wait.'),
}


def connect(path: str = ':memory:') -> sqlite3.Connection:
    conn = sqlite3.connect(path, isolation_level=None)
    conn.executescript(SCHEMA)
    conn.executemany('INSERT INTO order_line VALUES (?, ?, ?, ?)', [
        ('L-1', 'BK-POEMS', 3, 3404), ('L-2', 'BK-NOTES', 2, 1522)])
    return conn


def classify(exc: sqlite3.Error) -> dict:
    """Map a driver exception to the tool's error contract by the constraint name inside it."""
    text = str(exc)
    for key, (code, retryable, hint) in CONTRACT.items():
        if key in text:
            return {'ok': False, 'code': code, 'retryable': retryable, 'hint': hint, 'constraint': key}
    return {'ok': False, 'code': 'UNCLASSIFIED', 'retryable': False, 'hint': 'Stop and hand the case to a person.', 'constraint': None}


def propose_return(conn: sqlite3.Connection, return_id: str, line_id: str, qty: int, refund_cents: int, status: str = 'open') -> dict:
    """The write tool the agent calls. Returns a typed result instead of raising."""
    try:
        conn.execute('BEGIN IMMEDIATE')
        conn.execute('INSERT INTO book_return VALUES (?, ?, ?, ?, ?)', (return_id, line_id, qty, refund_cents, status))
        conn.execute('COMMIT')
        return {'ok': True, 'code': 'CREATED', 'return_id': return_id}
    except sqlite3.Error as exc:
        if conn.in_transaction:
            conn.execute('ROLLBACK')
        return classify(exc)


SCRIPT = [  # (what the agent proposes, arguments)
    ('valid return of 1 of 3', ('R-1', 'L-1', 1, 1135)),
    ('second open return on the same line', ('R-2', 'L-1', 1, 1135)),
    ('more copies than ordered on L-2', ('R-3', 'L-2', 3, 1522)),
    ('refund above what was paid for L-2', ('R-4', 'L-2', 1, 1600)),
    ('zero copies', ('R-5', 'L-2', 0, 0)),
    ('line that does not exist', ('R-6', 'L-9', 1, 500)),
    ('valid return of 1 of 2 on L-2', ('R-7', 'L-2', 1, 761)),
]


def run() -> list[dict]:
    conn = connect()
    rows = []
    for label, args in SCRIPT:
        rows.append({'proposal': label, **propose_return(conn, *args)})
    rows.append({'proposal': 'rows stored', 'ok': True,
                 'code': ','.join(r[0] for r in conn.execute('SELECT return_id FROM book_return ORDER BY return_id'))})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args()
    rows = run()
    if args.json:
        print(json.dumps(rows, indent=1))
        return
    print('sqlite', sqlite3.sqlite_version)
    for r in rows:
        print(f"{r['proposal']:<38} -> {r['code']:<24} retryable={r.get('retryable', '-')}")


if __name__ == '__main__':
    main()
