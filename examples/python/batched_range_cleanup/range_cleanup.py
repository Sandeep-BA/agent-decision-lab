"""Delete a growing range of completed tasks under a per-attempt budget: one statement versus committed batches.

Author: Sandeep Belgavi. Companion to the aicassindra.com guide on Temporal Server 1.33 batched history-task cleanup.

A queue table receives NEW_PER_ROUND completed tasks every checkpoint. Each checkpoint tries to delete every
completed task below the ack level within a budget. The budget is counted in SQLite virtual-machine steps
through a progress handler, not in seconds, so runs are deterministic on one SQLite build. When the budget runs
out the current statement is interrupted and its transaction rolls back.

  single  - one DELETE for the whole range (the pre-1.33 shape, and the 1.33 default of batch size 0)
  batched - DELETE ... IN (SELECT ... LIMIT n), each batch committed on its own (batch size > 0)

Synthetic data, local file database in a temporary directory. No Temporal code is used.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import tempfile
from pathlib import Path

BACKLOG = 40_000        # completed tasks waiting after an outage
NEW_PER_ROUND = 4_000   # tasks completed between two checkpoints
BUDGET_STEPS = 200      # progress-handler calls allowed per checkpoint attempt
STEP_OPS = 1_000        # SQLite VM instructions per progress-handler call
BATCH = 2_000
ROUNDS = 8


class Budget:
    def __init__(self, conn: sqlite3.Connection, steps: int):
        self.left = steps
        conn.set_progress_handler(self._tick, STEP_OPS)

    def _tick(self) -> int:
        self.left -= 1
        return 1 if self.left < 0 else 0  # non-zero interrupts the running statement


def setup(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(path, isolation_level=None)
    conn.execute('PRAGMA journal_mode=WAL')
    conn.execute('CREATE TABLE history_tasks (task_id INTEGER PRIMARY KEY, shard INTEGER, payload BLOB)')
    return conn


def add(conn: sqlite3.Connection, start: int, n: int) -> int:
    conn.execute('BEGIN')
    conn.executemany('INSERT INTO history_tasks VALUES (?, 7, zeroblob(64))', ((i,) for i in range(start, start + n)))
    conn.execute('COMMIT')
    return start + n


def cleanup(conn: sqlite3.Connection, ack: int, mode: str) -> tuple[int, bool]:
    """Returns (rows deleted and committed in this attempt, whether the attempt was interrupted)."""
    budget = Budget(conn, BUDGET_STEPS)
    deleted = 0
    try:
        if mode == 'single':
            conn.execute('BEGIN')
            cur = conn.execute('DELETE FROM history_tasks WHERE task_id < ?', (ack,))
            conn.execute('COMMIT')
            deleted = cur.rowcount
        else:
            while True:
                conn.execute('BEGIN')
                cur = conn.execute('DELETE FROM history_tasks WHERE task_id IN '
                                   '(SELECT task_id FROM history_tasks WHERE task_id < ? ORDER BY task_id LIMIT ?)',
                                   (ack, BATCH))
                conn.execute('COMMIT')
                deleted += cur.rowcount
                if cur.rowcount < BATCH:
                    break
        return deleted, False
    except sqlite3.OperationalError:  # 'interrupted'
        if conn.in_transaction:
            conn.execute('ROLLBACK')
        return deleted, True
    finally:
        conn.set_progress_handler(None, 0)
        del budget


def simulate(mode: str, rounds: int = ROUNDS) -> list[dict]:
    with tempfile.TemporaryDirectory(prefix='cleanup-') as tmp:
        conn = setup(Path(tmp) / 'queue.db')
        next_id = add(conn, 1, BACKLOG)
        out = []
        for r in range(1, rounds + 1):
            next_id = add(conn, next_id, NEW_PER_ROUND)
            ack = next_id  # everything written so far has completed
            deleted, interrupted = cleanup(conn, ack, mode)
            remaining = conn.execute('SELECT count(*) FROM history_tasks WHERE task_id < ?', (ack,)).fetchone()[0]
            out.append({'round': r, 'deleted': deleted, 'interrupted': interrupted, 'remaining': remaining})
        conn.close()
        return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args()
    res = {m: simulate(m) for m in ('single', 'batched')}
    if args.json:
        print(json.dumps(res, indent=1))
        return
    print(f'sqlite {sqlite3.sqlite_version}; backlog={BACKLOG} new_per_round={NEW_PER_ROUND} '
          f'budget={BUDGET_STEPS}x{STEP_OPS} VM ops batch={BATCH}')
    for m, rows in res.items():
        print(m.ljust(8), ' '.join(f"r{x['round']}:{x['remaining']}{'*' if x['interrupted'] else ''}" for x in rows))
    print('(* = attempt interrupted by the budget; numbers are rows still below the ack level)')


if __name__ == '__main__':
    main()
