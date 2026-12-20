"""Per-field source precedence: an agent may fill and refresh fields, but not undo a person. Author: Sandeep Belgavi."""
import random
import sqlite3

# Higher wins. The order is decided per field, because the best source differs per field.
RANK = {
    'category': {'person': 3, 'import': 2, 'agent': 1},
    'language': {'person': 3, 'import': 2, 'agent': 1},
    'parcel_status': {'import': 3, 'person': 2, 'agent': 1},
}


def connect():
    db = sqlite3.connect(':memory:')
    db.execute('create table field(case_id text, name text, value text, source text, actor text, version integer, primary key(case_id, name))')
    db.execute('create table suggestion(case_id text, name text, value text, source text, actor text, against_version integer)')
    db.execute('create table history(case_id text, name text, value text, source text, actor text, result text)')
    return db


def write(db, case_id, name, value, source, actor, policy='precedence'):
    """Returns applied, unchanged or suggested. value None means: deliberately empty."""
    with db:
        db.execute('begin immediate')
        row = db.execute('select value, source, version from field where case_id = ? and name = ?', (case_id, name)).fetchone()
        if row is None or policy == 'last_write':
            result = 'applied'
        elif source == row[1] or RANK[name][source] > RANK[name][row[1]]:
            result = 'unchanged' if (value, source) == row[:2] else 'applied'
        else:
            result = 'unchanged' if value == row[0] else 'suggested'
        version = row[2] if row else 0
        if result == 'applied':
            db.execute('insert into field values (?,?,?,?,?,?) on conflict(case_id, name) do update set value = excluded.value, '
                       'source = excluded.source, actor = excluded.actor, version = excluded.version',
                       (case_id, name, value, source, actor, version + 1))
        elif result == 'suggested':
            db.execute('delete from suggestion where case_id = ? and name = ? and source = ?', (case_id, name, source))
            db.execute('insert into suggestion values (?,?,?,?,?,?)', (case_id, name, value, source, actor, version))
        db.execute('insert into history values (?,?,?,?,?,?)', (case_id, name, value, source, actor, result))
        return result


def release(db, case_id, name, actor):
    """A person hands the field back to automation. The value stays until a source writes it."""
    with db:
        cur = db.execute("update field set source = 'agent', actor = ?, version = version + 1 where case_id = ? and name = ?", (actor, case_id, name))
        db.execute("insert into history values (?,?,null,'person',?,'released')", (case_id, name, actor))
        return cur.rowcount == 1


def accept(db, case_id, name, actor):
    """A person accepts the open suggestion, if the field did not change since it was made."""
    with db:
        db.execute('begin immediate')
        s = db.execute('select s.value from suggestion s join field f on f.case_id = s.case_id and f.name = s.name '
                       'and f.version = s.against_version where s.case_id = ? and s.name = ?', (case_id, name)).fetchone()
        if s is None:
            return False
        db.execute("update field set value = ?, source = 'person', actor = ?, version = version + 1 where case_id = ? and name = ?", (s[0], actor, case_id, name))
        db.execute('delete from suggestion where case_id = ? and name = ?', (case_id, name))
        return True


def value(db, case_id, name):
    return db.execute('select value, source from field where case_id = ? and name = ?', (case_id, name)).fetchone()


def nightly(policy, cases=1000, nights=5, seed=20):
    """Agents fill a category, people correct some or clear it, agents run again every night. Counts corrections that survive."""
    rng = random.Random(seed)
    db = connect()
    labels = ['damaged', 'late', 'wrong item', 'question']
    fixed = {}
    for n in range(cases):
        case = f'CASE-{n:04}'
        write(db, case, 'category', rng.choice(labels), 'agent', 'triage-v1', policy)
        roll = rng.random()
        if roll < 0.12:
            fixed[case] = rng.choice(labels)
        elif roll < 0.15:
            fixed[case] = None
        if case in fixed:
            write(db, case, 'category', fixed[case], 'person', 'Geetha', policy)
    for night in range(nights):
        for n in range(cases):
            write(db, f'CASE-{n:04}', 'category', rng.choice(labels), 'agent', f'triage-v{night + 2}', policy)
    kept = sum(value(db, c, 'category') == (v, 'person') for c, v in fixed.items())
    cleared = [c for c, v in fixed.items() if v is None]
    return {'corrections': len(fixed), 'kept': kept, 'cleared': len(cleared),
            'cleared_still_empty': sum(value(db, c, 'category')[0] is None for c in cleared),
            'open_suggestions': db.execute('select count(*) from suggestion').fetchone()[0]}


def main():
    db = connect()
    steps = [
        ('agent fills category', write(db, 'CASE-9410', 'category', 'late', 'agent', 'triage-v1')),
        ('person corrects it', write(db, 'CASE-9410', 'category', 'damaged', 'person', 'Geetha')),
        ('agent runs again', write(db, 'CASE-9410', 'category', 'late', 'agent', 'triage-v2')),
        ('agent agrees', write(db, 'CASE-9410', 'category', 'damaged', 'agent', 'triage-v3')),
        ('person clears language', write(db, 'CASE-9410', 'language', None, 'person', 'Jenya')),
        ('agent wants to refill it', write(db, 'CASE-9410', 'language', 'kn', 'agent', 'triage-v3')),
        ('person types parcel status', write(db, 'CASE-9410', 'parcel_status', 'lost', 'person', 'Jenya')),
        ('carrier import arrives', write(db, 'CASE-9410', 'parcel_status', 'delivered', 'import', 'carrier')),
    ]
    for text, result in steps:
        print(f'{text:28}{result}')
    for name in RANK:
        print(f'{name:28}{value(db, "CASE-9410", name)}')
    print('release category, agent again:', release(db, 'CASE-9410', 'category', 'Geetha'), write(db, 'CASE-9410', 'category', 'late', 'agent', 'triage-v4'))
    print('\nnightly agent run over 1000 cases, 5 nights')
    for policy in ('last_write', 'precedence'):
        print(f'{policy:12}', nightly(policy))


if __name__ == '__main__':
    main()
