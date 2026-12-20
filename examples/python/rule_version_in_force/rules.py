"""Pick the rule version that governs a case by date, in SQLite. Author: Sandeep Belgavi.

Two time lines are kept. valid_from/valid_to say for which dates a value applies. known_from/known_to say
between which dates the system believed that. Both intervals are half open. Nothing is ever updated in place
except known_to, so an old decision can be replayed with the knowledge of its own day.
"""
import sqlite3
from datetime import date

FOREVER = '9999-12-31'
# Which date of the case selects the version. This is policy, so it lives in code review, not in a prompt.
GOVERNING_DATE = {'return_window_days': 'ordered_on', 'return_fee_cents': 'requested_on'}


def connect():
    db = sqlite3.connect(':memory:')
    db.execute('create table rule_version(kind text, value integer, valid_from text, valid_to text, known_from text, known_to text)')
    db.execute('create table decision(case_id text, kind text, governing_date text, value integer, outcome text, decided_on text)')
    return db


def publish(db, kind, value, valid_from, known_from, valid_to=FOREVER):
    """Make value apply in [valid_from, valid_to) as known from known_from on. Covers new versions and corrections."""
    if not valid_from < valid_to:
        raise ValueError('empty period')
    with db:
        db.execute('begin immediate')
        rows = db.execute('select rowid, value, valid_from, valid_to, known_from from rule_version where kind = ? and known_to = ? '
                          'and valid_from < ? and ? < valid_to', (kind, FOREVER, valid_to, valid_from)).fetchall()
        for rowid, old, start, end, known in rows:
            if known > known_from:
                raise ValueError('knowledge must move forward')
            db.execute('update rule_version set known_to = ? where rowid = ?', (known_from, rowid))
            if start < valid_from:
                db.execute('insert into rule_version values (?,?,?,?,?,?)', (kind, old, start, valid_from, known_from, FOREVER))
            if valid_to < end:
                db.execute('insert into rule_version values (?,?,?,?,?,?)', (kind, old, valid_to, end, known_from, FOREVER))
        db.execute('insert into rule_version values (?,?,?,?,?,?)', (kind, value, valid_from, valid_to, known_from, FOREVER))


def in_force(db, kind, on, known_at=None):
    """The one value for a date, as known at known_at (default: today's knowledge). Never guesses."""
    known_at = known_at or '9999-12-30'
    rows = db.execute('select value, valid_from from rule_version where kind = ? and valid_from <= ? and ? < valid_to '
                      'and known_from <= ? and ? < known_to', (kind, on, on, known_at, known_at)).fetchall()
    if len(rows) != 1:
        raise LookupError(f'{len(rows)} versions of {kind} for {on}')
    return rows[0]


def gaps(db, kind):
    """Holes and overlaps in the current time line, as (end of one, start of next)."""
    rows = db.execute('select valid_from, valid_to from rule_version where kind = ? and known_to = ? order by valid_from', (kind, FOREVER)).fetchall()
    return [(a[1], b[0]) for a, b in zip(rows, rows[1:]) if a[1] != b[0]]


def days(a, b):
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def decide_return(db, case, governed_by=None, known_at=None, record=True):
    kind = 'return_window_days'
    field = governed_by or GOVERNING_DATE[kind]
    limit, version = in_force(db, kind, case[field], known_at or case['decided_on'])
    used = days(case['delivered_on'], case['requested_on'])
    outcome = 'accept' if used <= limit else 'refuse'
    if record:
        with db:
            db.execute('insert into decision values (?,?,?,?,?,?)', (case['id'], kind, case[field], limit, outcome, case['decided_on']))
    return {'case': case['id'], 'limit': limit, 'version_from': version, 'days_used': used, 'outcome': outcome}


def affected_by_correction(db, kind):
    """Recorded decisions whose governing date now has another value."""
    out = []
    for case_id, on, value, outcome in db.execute('select case_id, governing_date, value, outcome from decision where kind = ?', (kind,)).fetchall():
        now = in_force(db, kind, on)[0]
        if now != value:
            out.append((case_id, value, now, outcome))
    return out


CASES = [
    dict(id='CASE-9401', ordered_on='2026-11-20', delivered_on='2026-11-24', requested_on='2026-12-16', decided_on='2026-12-17'),
    dict(id='CASE-9402', ordered_on='2026-12-02', delivered_on='2026-12-04', requested_on='2026-12-15', decided_on='2026-12-16'),
    dict(id='CASE-9403', ordered_on='2026-11-30', delivered_on='2026-12-03', requested_on='2026-12-19', decided_on='2026-12-20'),
    dict(id='CASE-9404', ordered_on='2026-12-01', delivered_on='2026-12-03', requested_on='2026-12-19', decided_on='2026-12-20'),
]


def sample():
    db = connect()
    publish(db, 'return_window_days', 30, '2026-01-01', '2026-01-01')
    publish(db, 'return_window_days', 14, '2026-12-01', '2026-11-15')
    return db


def main():
    db = sample()
    print('governing date     ' + ''.join(f"{c['id']:>18}" for c in CASES))
    for field in ('ordered_on', 'delivered_on', 'requested_on', 'decided_on'):
        cells = [decide_return(db, c, field, record=False) for c in CASES]
        print(f'{field:19}' + ''.join(f"{r['limit']:>4} {r['outcome']:>13}" for r in cells))

    print('\ncorrection')
    db = connect()
    publish(db, 'return_window_days', 30, '2026-01-01', '2026-01-01')
    publish(db, 'return_window_days', 10, '2026-12-01', '2026-11-15')   # typed 10, meant 14
    early = dict(id='CASE-9405', ordered_on='2026-12-01', delivered_on='2026-12-02', requested_on='2026-12-14', decided_on='2026-12-14')
    print('decided 12-14:     ', decide_return(db, early))
    publish(db, 'return_window_days', 14, '2026-12-01', '2026-12-16')
    print('replay as of 12-14:', decide_return(db, early, record=False))
    print('with the correction:', decide_return(db, early, known_at='2026-12-16', record=False))
    print('decisions to review:', affected_by_correction(db, 'return_window_days'))
    print('rows kept:', db.execute('select count(*) from rule_version').fetchone()[0], 'gaps:', gaps(db, 'return_window_days'))


if __name__ == '__main__':
    main()
