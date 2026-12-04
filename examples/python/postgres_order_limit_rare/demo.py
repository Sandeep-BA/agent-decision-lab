"""Why PostgreSQL LIMIT Queries Can Scan Past Thousands of Rows. Author: Sandeep Belgavi. Synthetic inputs only.

Creates a disposable loopback PostgreSQL cluster with initdb/pg_ctl from PG_BIN, loads fixture.sql,
captures EXPLAIN (ANALYZE, BUFFERS) before and after adding a (state, created_at) index, and checks
that the answer is identical in both cases.
"""
import json, os, pathlib, socket, subprocess, tempfile

QUERY = ("SELECT artifact_id, created_at FROM artifact_probe WHERE state = 'legacy_pending' "
         "ORDER BY created_at DESC LIMIT 1")


def _exe(binary, name):
    return str(binary / (name + '.exe' if os.name == 'nt' else name))


def _quiet(cmd):
    # pg_ctl start leaves the postmaster holding inherited handles; capturing its pipes
    # would block until the server exits, so output is discarded (the server writes server.log).
    p = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=120)
    if p.returncode:
        raise RuntimeError(f'{cmd[0]} exited {p.returncode}; see server.log')


def scan_node(plan):
    """Return the node that reads artifact_probe (the work hidden below Limit)."""
    found = None
    stack = [plan]
    while stack:
        n = stack.pop()
        if n.get('Relation Name') == 'artifact_probe':
            found = n
        stack.extend(n.get('Plans', []))
    return found


def summarize(plan):
    n = scan_node(plan)
    return {
        'node': n['Node Type'],
        'index': n.get('Index Name'),
        'actual_rows': n['Actual Rows'],
        'rows_removed_by_filter': n.get('Rows Removed by Filter', 0),
        'shared_hit_blocks': n.get('Shared Hit Blocks', 0),
        'shared_read_blocks': n.get('Shared Read Blocks', 0),
    }


def run():
    import psycopg  # imported here so the offline tests run without the driver

    binary = pathlib.Path(os.environ['PG_BIN'])
    with tempfile.TemporaryDirectory(prefix='artifact-order-limit-') as d:
        root = pathlib.Path(d)
        data = root / 'cluster'
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
        _quiet([_exe(binary, 'initdb'), '-D', str(data), '-U', 'fixture', '-A', 'trust', '-E', 'UTF8', '--no-locale'])
        started = False
        try:
            _quiet([_exe(binary, 'pg_ctl'), '-D', str(data), '-l', str(root / 'server.log'),
                    '-o', f'-h 127.0.0.1 -p {port} -c max_connections=10', '-w', 'start'])
            started = True
            dsn = f'host=127.0.0.1 port={port} user=fixture dbname=postgres'
            with psycopg.connect(dsn, autocommit=True) as c:
                version = c.execute('SHOW server_version').fetchone()[0]
                c.execute(pathlib.Path(__file__).with_name('fixture.sql').read_text())
                # Reference answer computed without the ORDER BY/LIMIT path.
                ref = c.execute("SELECT max(artifact_id) FROM artifact_probe WHERE state = 'legacy_pending'").fetchone()[0]
                before = c.execute('EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) ' + QUERY).fetchone()[0][0]
                result_before = c.execute(QUERY).fetchone()
                c.execute('CREATE INDEX artifact_probe_state_created ON artifact_probe (state, created_at)')
                c.execute('ANALYZE artifact_probe')
                after = c.execute('EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) ' + QUERY).fetchone()[0][0]
                result_after = c.execute(QUERY).fetchone()
                absent = c.execute("SELECT count(*) FROM (SELECT 1 FROM artifact_probe WHERE state = 'no_such_state' "
                                   "ORDER BY created_at DESC LIMIT 1) q").fetchone()[0]
        finally:
            if started:
                _quiet([_exe(binary, 'pg_ctl'), '-D', str(data), '-m', 'fast', '-w', 'stop'])
    assert ref == 10000, ref
    assert result_before[0] == 10000 and result_before == result_after, (result_before, result_after)
    assert absent == 0
    b, a = summarize(before['Plan']), summarize(after['Plan'])
    # The composite index must reach the first qualifying row without discarding candidates.
    assert a['rows_removed_by_filter'] == 0, a
    return {
        'tested': True,
        'server_version': version,
        'result_artifact_id': result_before[0],
        'before': b,
        'after': a,
        'before_execution_ms': before['Execution Time'],
        'after_execution_ms': after['Execution Time'],
        'note': 'Plans are whatever the local optimizer chose; timing is not a portable benchmark.',
    }


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
