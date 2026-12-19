"""Reversible merge of duplicate help-desk cases. Author: Sandeep Belgavi.

An agent proposes a merge; deterministic rules decide; a redirect row records it.
Notes keep the case id they were written to, so removing the redirect undoes the merge.
"""
import sqlite3

SCHEMA = """
create table cases(id text primary key, customer text not null, status text not null, version integer not null default 1);
create table redirects(absorbed text primary key references cases(id), survivor text not null references cases(id),
                       proposed_by text not null, approved_by text not null, evidence text not null,
                       check (absorbed <> survivor));
create table notes(id integer primary key, case_id text not null references cases(id), body text not null);
create table refunds(case_id text not null references cases(id), order_item text not null unique, cents integer not null);
"""


class MergeRefused(Exception):
    """Carries a stable reason code for the agent."""


def open_store():
    db = sqlite3.connect(':memory:', isolation_level=None)
    db.execute('pragma foreign_keys = on')
    db.executescript(SCHEMA)
    return db


def root(db, case_id):
    """Follow redirects to the case that is currently open for work."""
    row = db.execute("""
        with recursive chain(id, depth) as (
          select ?, 0 union all
          select r.survivor, depth + 1 from chain join redirects r on r.absorbed = chain.id)
        select id from chain order by depth desc limit 1""", (case_id,)).fetchone()
    return row[0]


def members(db, case_id):
    """Every case id whose redirects lead to the same root."""
    top = root(db, case_id)
    return sorted(r[0] for r in db.execute("""
        with recursive tree(id) as (
          select ? union all select r.absorbed from tree join redirects r on r.survivor = tree.id)
        select id from tree""", (top,)))


def view(db, case_id):
    ids = members(db, case_id)
    marks = ','.join('?' * len(ids))
    notes = db.execute(f'select case_id, body from notes where case_id in ({marks}) order by id', ids).fetchall()
    return {'root': root(db, case_id), 'members': ids, 'notes': notes}


def propose_merge(db, absorbed, survivor, seen, evidence, proposed_by='agent', approved_by=None):
    """seen maps each case id to the version the proposer read. Returns the resulting root.

    The redirect names the case the evidence was about, not the current root, so a later undo
    moves the right group.
    """
    db.execute('begin immediate')
    try:
        rows = {r[0]: r[1:] for r in db.execute('select id, customer, status, version from cases where id in (?, ?)', (absorbed, survivor))}
        if len(rows) < 2:
            raise MergeRefused('UNKNOWN_CASE')
        if root(db, absorbed) != absorbed:
            raise MergeRefused('ALREADY_MERGED')
        target = root(db, survivor)
        if target == absorbed:
            raise MergeRefused('WOULD_CYCLE')
        if rows[absorbed][0] != rows[survivor][0]:
            raise MergeRefused('DIFFERENT_CUSTOMER')
        if any(rows[c][2] != seen.get(c) for c in rows):
            raise MergeRefused('STALE_READ')
        if db.execute('select 1 from refunds where case_id = ?', (absorbed,)).fetchone() and not approved_by:
            raise MergeRefused('NEEDS_PERSON')
        db.execute('insert into redirects values (?, ?, ?, ?, ?)',
                   (absorbed, survivor, proposed_by, approved_by or 'rule:same-customer', evidence))
        db.execute('update cases set version = version + 1 where id in (?, ?)', (absorbed, survivor))
        db.execute('commit')
        return target
    except BaseException:
        db.execute('rollback')
        raise


def undo_merge(db, absorbed):
    cur = db.execute('delete from redirects where absorbed = ?', (absorbed,))
    if cur.rowcount != 1:
        raise MergeRefused('NOT_MERGED')


def add_note(db, case_id, body):
    """Store the id the writer used. The view resolves it."""
    db.execute('insert into notes(case_id, body) values (?, ?)', (case_id, body))


def destructive_merge(db, absorbed, survivor):
    """The usual shortcut: rewrite children. Kept only to show what undo loses."""
    db.execute('update notes set case_id = ? where case_id = ?', (survivor, absorbed))


def flatten(db):
    """Path compression: every redirect points straight at its root. Also loses undo."""
    for (a,) in db.execute('select absorbed from redirects').fetchall():
        db.execute('update redirects set survivor = ? where absorbed = ?', (root(db, a), a))


def seed():
    db = open_store()
    db.executemany('insert into cases(id, customer, status) values (?, ?, ?)', [
        ('CASE-201', 'Jenya', 'open'), ('CASE-202', 'Jenya', 'open'),
        ('CASE-203', 'Jenya', 'open'), ('CASE-204', 'Tanishka', 'open')])
    for c, b in [('CASE-201', 'Atlas arrived with a torn cover'), ('CASE-202', 'Second message about the torn atlas'),
                 ('CASE-203', 'Photo of the atlas cover attached'), ('CASE-204', 'Torn cover on an atlas')]:
        add_note(db, c, b)
    return db


def attempt(fn, *a, **k):
    try:
        return f'ok {fn(*a, **k)}'
    except MergeRefused as e:
        return f'refused {e}'


def main():
    db = seed()
    v1 = {'CASE-201': 1, 'CASE-202': 1, 'CASE-203': 1, 'CASE-204': 1}
    print('202 into 201         ', attempt(propose_merge, db, 'CASE-202', 'CASE-201', v1, 'same order item'))
    print('204 into 201         ', attempt(propose_merge, db, 'CASE-204', 'CASE-201', {**v1, 'CASE-201': 2}, 'similar text'))
    print('203 into 202, stale  ', attempt(propose_merge, db, 'CASE-203', 'CASE-202', v1, 'same photo'))
    print('203 into 202, re-read', attempt(propose_merge, db, 'CASE-203', 'CASE-202', {**v1, 'CASE-202': 2}, 'same photo'))
    print('201 into 203         ', attempt(propose_merge, db, 'CASE-201', 'CASE-203', {'CASE-201': 3, 'CASE-203': 2}, 'reverse'))
    add_note(db, 'CASE-202', 'Customer replied to the old case number')
    before = view(db, 'CASE-202')
    print('view of 202          ', before['root'], before['members'], len(before['notes']), 'notes')
    undo_merge(db, 'CASE-202')
    for c in ('CASE-201', 'CASE-202', 'CASE-203'):
        w = view(db, c)
        print(f'after undo, {c} ', w['root'], len(w['notes']), 'notes')


if __name__ == '__main__':
    main()
