"""Run audit.sql statement by statement on ONE connection, the way a pooled session is reused. Author: Sandeep Belgavi.
Usage: PG_DSN='host=localhost port=5432 user=postgres dbname=scratch' python run_probe.py audit.sql
Use a scratch database: the script drops and recreates the tables refunds and refund_audit.
"""
import json, os, re, sys
import psycopg

sql = open(sys.argv[1], encoding='utf-8').read()
body = re.sub(r'(?m)^\\set.*$', '', sql)
stmts, buf, in_fn = [], [], False
for line in body.splitlines():
    if line.startswith('\\echo'):
        stmts.append(('echo', line[7:-1])); continue
    if line.startswith('--') and not in_fn:
        continue
    buf.append(line)
    if '$$' in line:
        in_fn = line.count('$$') % 2 == 1 and not in_fn or (in_fn and line.count('$$') % 2 == 0)
    if line.rstrip().endswith(';') and not in_fn:
        for s in re.split(r';\s+(?=(?:SET|UPDATE|SELECT|RESET)\b)', '\n'.join(buf)):
            stmts.append(('sql', s.strip().rstrip(';')))
        buf = []
conn = psycopg.connect(os.environ['PG_DSN'], autocommit=True)
log = []
for kind, s in stmts:
    if kind == 'echo':
        log.append({'step': s}); print(s); continue
    try:
        cur = conn.execute(s)
        rows = cur.fetchall() if cur.description else None
        log.append({'sql': s.split('\n')[0][:90], 'rows': rows})
        if rows is not None and not s.startswith(('CREATE', 'DROP', 'INSERT')):
            print('  ok', s.split('\n')[0][:70], '->', rows)
        else:
            print('  ok', s.split('\n')[0][:70])
    except Exception as e:
        msg = str(e).splitlines()[0]
        log.append({'sql': s.split('\n')[0][:90], 'error': msg}); print('  ERROR', s.split('\n')[0][:70], '->', msg)
json.dump(log, open('probe-output.json', 'w'), indent=1, default=str)
