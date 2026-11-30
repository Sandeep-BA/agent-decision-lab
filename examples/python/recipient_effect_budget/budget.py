"""Per-recipient side-effect budgets for agent actions, enforced in SQLite. Author: Sandeep Belgavi.

The agent proposes an effect (send a reminder, open a case, grant goodwill points). Deterministic code
asks the ledger to reserve budget first, performs the effect only if the reservation succeeded, then
settles it, or releases it if the effect failed. The ledger counts reserved and settled rows in a
sliding window per recipient and kind, inside one write transaction (BEGIN IMMEDIATE), so two agent
runs cannot both pass the check and both act.
"""
import json, sqlite3
from dataclasses import dataclass, asdict

# Budgets per kind: at most max_count effects and at most max_value in total, per recipient, per window.
POLICY = {
    'reminder_email': {'max_count': 2, 'max_value': None, 'window_s': 86400},
    'open_case': {'max_count': 3, 'max_value': None, 'window_s': 86400},
    'goodwill_points': {'max_count': None, 'max_value': 30, 'window_s': 30 * 86400},
}


@dataclass
class Decision:
    allowed: bool
    reservation_id: int | None
    reason: str
    limit: str
    used_count: int
    used_value: float
    next_allowed_at: int | None

    def for_agent(self):
        """What the agent sees: enough to explain and re-plan, nothing it can use to reset the budget."""
        d = asdict(self)
        d.pop('reservation_id')
        return d


def describe(p):
    parts = []
    if p['max_count'] is not None:
        parts.append(f"{p['max_count']} per {p['window_s'] // 3600} h")
    if p['max_value'] is not None:
        parts.append(f"value {p['max_value']} per {p['window_s'] // 86400} days")
    return ', '.join(parts)


def connect(path=':memory:', timeout=5.0):
    db = sqlite3.connect(path, timeout=timeout, isolation_level=None, check_same_thread=False)
    db.execute('pragma journal_mode=wal')
    db.execute("""create table if not exists effects(
        id integer primary key, recipient text not null, kind text not null, value real not null default 0,
        status text not null check (status in ('reserved','settled','released')),
        at integer not null, idempotency_key text unique, run_id text)""")
    db.execute('create index if not exists effects_window on effects(recipient, kind, at)')
    return db


def _usage(db, recipient, kind, now, window_s):
    rows = db.execute("""select at, value from effects where recipient=? and kind=? and status in ('reserved','settled')
                         and at > ? order by at""", (recipient, kind, now - window_s)).fetchall()
    return rows


def reserve(db, recipient, kind, now, value=0, idempotency_key=None, run_id=None, policy=POLICY):
    p = policy[kind]
    db.execute('begin immediate')
    try:
        if idempotency_key is not None:
            old = db.execute('select id, status from effects where idempotency_key=?', (idempotency_key,)).fetchone()
            if old is not None:
                db.execute('commit')
                rows = _usage(db, recipient, kind, now, p['window_s'])
                return Decision(old[1] != 'released', old[0], 'same idempotency key: returning the earlier reservation',
                                describe(p), len(rows), float(sum(v for _, v in rows)), None)
        rows = _usage(db, recipient, kind, now, p['window_s'])
        count, total = len(rows), float(sum(v for _, v in rows))
        reason = None
        if p['max_count'] is not None and count + 1 > p['max_count']:
            reason = 'count_budget_exhausted'
            # The window frees one slot when the oldest counted effect leaves it.
            next_at = rows[count - p['max_count']][0] + p['window_s']
        elif p['max_value'] is not None and total + value > p['max_value']:
            reason = 'value_budget_exhausted'
            need, freed, next_at = total + value - p['max_value'], 0, None
            for at, v in rows:
                freed += v
                if freed >= need:
                    next_at = at + p['window_s']
                    break
        if reason:
            db.execute('commit')
            return Decision(False, None, reason, describe(p), count, total, next_at)
        cur = db.execute("insert into effects(recipient, kind, value, status, at, idempotency_key, run_id) values (?,?,?,?,?,?,?)",
                         (recipient, kind, value, 'reserved', now, idempotency_key, run_id))
        db.execute('commit')
        return Decision(True, cur.lastrowid, 'reserved', describe(p), count + 1, float(total + value), None)
    except Exception:
        db.execute('rollback')
        raise


def settle(db, reservation_id):
    db.execute("update effects set status='settled' where id=? and status='reserved'", (reservation_id,))


def release(db, reservation_id):
    db.execute("update effects set status='released' where id=? and status='reserved'", (reservation_id,))


def naive_check_then_act(db, recipient, kind, now, policy=POLICY, before_write=None):
    """The version that loses a race: read the count, (other runs read too), then write."""
    p = policy[kind]
    count = len(_usage(db, recipient, kind, now, p['window_s']))
    if before_write:
        before_write()
    if p['max_count'] is not None and count + 1 > p['max_count']:
        return False
    db.execute("insert into effects(recipient, kind, value, status, at) values (?,?,0,'settled',?)", (recipient, kind, now))
    return True


if __name__ == '__main__':
    db = connect()
    print(json.dumps(reserve(db, 'customer:geetha', 'reminder_email', 0, idempotency_key='CASE-4127:reminder:1').for_agent()))
