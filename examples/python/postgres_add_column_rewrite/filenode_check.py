"""CI check: which statements of a migration rewrite a table, and how long each one ran (and so held its lock).

Author: Sandeep Belgavi. Usage: PGURL=... python filenode_check.py migration.sql [--max-mb 100]
Applies the statements one by one inside a single transaction and ROLLS BACK at the end, so the database is left
unchanged. Run it against a scratch copy of the schema with representative data, never against production.
Exit code 1 if any statement rewrites a table larger than --max-mb without a '-- rewrite-ok' comment on its line.
"""
import argparse, json, os, re, sys, time
import psycopg

SNAP = ("select c.oid::regclass::text, pg_relation_filenode(c.oid), pg_relation_size(c.oid) from pg_class c "
        "join pg_namespace n on n.oid = c.relnamespace where c.relkind in ('r', 'm') "
        "and n.nspname not in ('pg_catalog', 'information_schema') and n.nspname not like 'pg_toast%'")


def statements(text):
    """Split on semicolons at line ends; keep a trailing '-- rewrite-ok' marker with its statement."""
    out, buf = [], []
    for line in text.splitlines():
        buf.append(line)
        if re.search(r';\s*(--.*)?$', line):
            stmt = '\n'.join(buf).strip()
            if re.sub(r'--.*', '', stmt).strip(' ;\n'):
                out.append(stmt)
            buf = []
    return out


def check(conn, stmts, max_mb):
    report, failed = [], False
    with conn.transaction(force_rollback=True):
        for s in stmts:
            before = {r[0]: r[1:] for r in conn.execute(SNAP).fetchall()}
            t0 = time.perf_counter()
            conn.execute(s)
            ms = round((time.perf_counter() - t0) * 1000, 1)
            after = {r[0]: r[1:] for r in conn.execute(SNAP).fetchall()}
            rewritten = [t for t in before if t in after and before[t][0] != after[t][0]]
            big = [t for t in rewritten if before[t][1] / 1048576 > max_mb]
            ok = not big or 'rewrite-ok' in s
            failed |= not ok
            report.append({'statement': s.splitlines()[0][:120], 'ms': ms, 'rewritten': rewritten,
                           'rewritten_mb_before': {t: round(before[t][1] / 1048576, 1) for t in rewritten}, 'ok': ok})
    return report, failed


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('migration')
    ap.add_argument('--max-mb', type=float, default=100.0)
    a = ap.parse_args()
    with psycopg.connect(os.environ['PGURL']) as conn:
        rep, bad = check(conn, statements(open(a.migration, encoding='utf-8').read()), a.max_mb)
    print(json.dumps(rep, indent=1))
    sys.exit(1 if bad else 0)
