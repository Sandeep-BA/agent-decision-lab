"""Measure which bad CSV rows COPY ... ON_ERROR ignore skips on PostgreSQL 18.

Author: Sandeep Belgavi. Usage: python probe_pg.py "postgresql://user@localhost:5432/scratch"
It drops and re-creates table orders_in: use a scratch database.
"""
import json, sys
import psycopg

from precheck import SAMPLE, split_for_copy

GOOD = 'ORD-801,Geetha,2,2026-12-20,Atlas\n'
BAD = {
    'not an integer': 'ORD-802,Jenya,two,2026-12-20,Poems\n',
    'invalid date': 'ORD-803,Tanishka,1,2026-13-40,Garden\n',
    'too long for varchar(12)': 'ORD-804,Dinky,1,2026-12-20,An extremely long title\n',
    'extra column': 'ORD-805,Hansini,1,2026-12-20,Atlas,extra\n',
    'missing column': 'ORD-806,Geetha,1,2026-12-20\n',
    'NOT NULL violation (empty customer)': 'ORD-807,,1,2026-12-20,Atlas\n',
    'CHECK violation (quantity 0)': 'ORD-808,Jenya,0,2026-12-20,Atlas\n',
    'duplicate primary key': 'ORD-801,Jenya,1,2026-12-20,Atlas\n',
    'unterminated quote': 'ORD-809,"Tanishka,1,2026-12-20,Atlas\n',
}
DDL = """drop table if exists orders_in; create table orders_in(order_ref text primary key, customer text not null,
 quantity int not null check (quantity > 0), ordered date not null, title varchar(12) not null)"""

def load(c, text, opts):
    c.execute(DDL)
    notices = []
    c.add_notice_handler(lambda d: notices.append(d.message_primary))
    try:
        with c.cursor() as cur:
            with cur.copy(f"copy orders_in from stdin with (format csv, {opts})") as cp:
                cp.write(text)
            rows = c.execute('select count(*) from orders_in').fetchone()[0]
        res = {'loaded': rows}
    except Exception as e:
        res = {'error': str(e).splitlines()[0]}
    c._notice_handlers.clear()
    res['notices'] = notices
    return res

def main(dsn):
    c = psycopg.connect(dsn, autocommit=True)
    out = {'server': c.execute('show server_version').fetchone()[0], 'single': {}, 'limits': {}}
    for name, line in BAD.items():
        out['single'][name] = {
            'stop': load(c, GOOD + line, "on_error stop"),
            'ignore': load(c, GOOD + line, "on_error ignore, log_verbosity verbose"),
        }
    three_bad = GOOD + BAD['not an integer'] + BAD['invalid date'] + BAD['too long for varchar(12)'] + 'ORD-810,Hansini,1,2026-12-21,Poems\n'
    for opts in ("on_error ignore", "on_error ignore, reject_limit 2", "on_error ignore, reject_limit 3", "on_error ignore, log_verbosity silent"):
        out['limits'][opts] = load(c, three_bad, opts)
    safe, quarantine = split_for_copy(SAMPLE)
    out['precheck_then_copy'] = {'quarantined': len(quarantine), **load(c, safe, 'on_error ignore')}
    print(json.dumps(out, indent=1))

if __name__ == '__main__':
    main(sys.argv[1])
