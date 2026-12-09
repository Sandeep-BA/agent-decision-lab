"""Measure how logical decoding reports unchanged TOASTed columns. Author: Sandeep Belgavi.
Synthetic book-store rows only; a disposable PostgreSQL 14 or newer with wal_level=logical (set PG_DSN)."""
import json, os, re

import psycopg

DSN = os.environ.get('PG_DSN', 'host=127.0.0.1 port=55439 user=postgres dbname=postgres')



def big(seed, n=12000):
    # md5 chain: incompressible text so the value is TOASTed out of line, not just compressed in line
    import hashlib
    out, h = [], seed.encode()
    while sum(map(len, out)) < n:
        h = hashlib.md5(h).hexdigest().encode()
        out.append(h.decode())
    return ''.join(out)[:n]


def run(identity):
    with psycopg.connect(DSN, autocommit=True) as c:
        c.execute("select pg_drop_replication_slot(slot_name) from pg_replication_slots where slot_name='probe'")
        c.execute('drop table if exists book_case')
        c.execute('create table book_case(id int primary key, status text, notes text, attachment jsonb)')
        c.execute(f'alter table book_case replica identity {identity}')
        c.execute("insert into book_case values (1, 'open', %s, %s)", (big('notes'), json.dumps({'scan': big('scan', 9000)})))
        c.execute("select pg_create_logical_replication_slot('probe', 'test_decoding')")
        c.execute("update book_case set status='refund_review' where id=1")            # notes, attachment unchanged
        c.execute("update book_case set notes=%s where id=1", (big('notes2'),))         # notes changed, attachment unchanged
        c.execute("update book_case set status='closed', attachment=attachment where id=1")  # attachment assigned to itself
        rows = c.execute("select data from pg_logical_slot_get_changes('probe', null, null, 'include-xids', '0')").fetchall()
        c.execute("select pg_drop_replication_slot('probe')")
        storage = c.execute("select pg_column_size(notes), octet_length(notes), pg_column_size(attachment) from book_case").fetchone()
    out = []
    for (d,) in rows:
        if not d.startswith('table'):
            continue
        # shorten long literals so the log is readable

        d = re.sub(r"'([0-9a-f]{40})[0-9a-f]+'", lambda m: f"'{m.group(1)[:8]}...({len(m.group(0))-2} chars)'", d)
        d = re.sub(r'"scan": "([0-9a-f]{8})[0-9a-f]+"', lambda m: f'"scan": "{m.group(1)}...(long)"', d)
        out.append(d)
    return storage, out


if __name__ == '__main__':
    with psycopg.connect(DSN) as c:
        print('server', c.execute('show server_version').fetchone()[0])
    for ident in ('default', 'full'):
        storage, out = run(ident)
        print(f'== replica identity {ident}; stored sizes notes={storage[0]} (text length {storage[1]}), attachment={storage[2]}')
        for line in out:
            print('  ', line)
