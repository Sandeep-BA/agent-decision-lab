"""Find-or-create for agent-initiated returns, deduplicated on a business key. Author: Sandeep Belgavi.

Two layers, because they stop different duplicates:
- request_id: the same call retried (a timeout, a network error). Remembered in `requests`.
- business key (order, normalised ISBN): a different call for the same fact (a re-planned or restarted
  agent run, two agents, a person and an agent). Enforced by a partial unique index over open returns,
  so a closed return does not block a genuinely new one.
"""
import re, sqlite3

OPEN = ('requested', 'approved')


def connect(path=':memory:'):
    db = sqlite3.connect(path, isolation_level=None, timeout=10, check_same_thread=False)
    db.execute("""create table if not exists returns(
        id integer primary key, order_id text not null, isbn13 text not null, reason text not null,
        status text not null, created_by text not null)""")
    db.execute("""create table if not exists requests(request_id text primary key, return_id integer not null)""")
    return db


def add_business_key(db):
    db.execute(f"""create unique index if not exists one_open_return_per_item
                   on returns(order_id, isbn13) where status in {OPEN}""")


def isbn13(raw):
    """Normalise an ISBN-13: drop hyphens and spaces, check the digit count and the check digit."""
    digits = re.sub(r'[\s-]', '', raw)
    if not re.fullmatch(r'\d{13}', digits):
        raise ValueError(f'not an ISBN-13: {raw!r}')
    total = sum(int(d) * (1 if i % 2 == 0 else 3) for i, d in enumerate(digits[:12]))
    if (10 - total % 10) % 10 != int(digits[12]):
        raise ValueError(f'bad ISBN-13 check digit: {raw!r}')
    return digits


def create_return(db, request_id, order_id, isbn, reason, created_by, normalise=True):
    """Returns (return_id, outcome) where outcome is 'created', 'replayed' (same request) or
    'existing' (another request already opened a return for the same order item)."""
    key_isbn = isbn13(isbn) if normalise else isbn
    db.execute('begin immediate')
    try:
        row = db.execute('select return_id from requests where request_id=?', (request_id,)).fetchone()
        if row:
            db.execute('commit')
            return row[0], 'replayed'
        try:
            cur = db.execute('insert into returns(order_id, isbn13, reason, status, created_by) values (?,?,?,?,?)',
                             (order_id, key_isbn, reason, 'requested', created_by))
            rid, outcome = cur.lastrowid, 'created'
        except sqlite3.IntegrityError:
            rid = db.execute(f'select id from returns where order_id=? and isbn13=? and status in {OPEN}', (order_id, key_isbn)).fetchone()[0]
            outcome = 'existing'
        db.execute('insert into requests(request_id, return_id) values (?,?)', (request_id, rid))
        db.execute('commit')
        return rid, outcome
    except Exception:
        db.execute('rollback')
        raise


def close(db, return_id, status='refunded'):
    db.execute('update returns set status=? where id=?', (status, return_id))


def count_open(db, order_id):
    return db.execute(f'select count(*) from returns where order_id=? and status in {OPEN}', (order_id,)).fetchone()[0]
