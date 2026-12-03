"""Measure SQLite WAL growth while a reader keeps a read transaction open. Author: Sandeep Belgavi.

Original teaching example. Every scenario creates a fresh database in a temporary directory, writes
synthetic help-desk events for Belgavi's Book Store one small transaction at a time, and reports the
size of the -wal file. Standard library only (sqlite3). Sizes depend on the page size and the SQLite
build, so expected.json records the SQLite version that produced it.
"""
import argparse, json, os, sqlite3, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROW = 'x' * 900          # about one row per quarter page, so 1,000 pages of WAL is roughly 4,000 commits
SCENARIOS = {
    'no_reader': {'reader': 'none'},
    'reader_held_open': {'reader': 'held'},
    'reader_with_gaps': {'reader': 'gaps'},
    'held_then_truncate': {'reader': 'held', 'after': 'truncate'},
    'held_then_size_limit': {'reader': 'held', 'after': 'limit'},
}


def wal_size(db):
    p = Path(str(db) + '-wal')
    return p.stat().st_size if p.exists() else 0


def run(name, commits=6000, page_size=4096):
    spec = SCENARIOS[name]
    with tempfile.TemporaryDirectory() as d:
        db = Path(d) / 'desk.db'
        w = sqlite3.connect(db, isolation_level=None)
        w.execute(f'PRAGMA page_size={page_size}')
        w.execute('PRAGMA journal_mode=WAL')
        w.execute('CREATE TABLE events(id INTEGER PRIMARY KEY, case_id TEXT, body TEXT)')
        if spec.get('after') == 'limit':
            w.execute('PRAGMA journal_size_limit=1048576')   # 1 MiB
        r = sqlite3.connect(db, isolation_level=None)
        held = False
        peak = 0
        for i in range(commits):
            if spec['reader'] == 'held' and not held and i == 10:
                r.execute('BEGIN')
                r.execute('SELECT count(*) FROM events').fetchone()   # the read transaction starts here
                held = True
            if spec['reader'] == 'gaps' and i % 500 == 10:
                r.execute('BEGIN')
                r.execute('SELECT count(*) FROM events').fetchone()
                held = True
            if spec['reader'] == 'gaps' and i % 500 == 400 and held:
                r.execute('COMMIT')                                   # a reader gap: no read transaction
                held = False
            w.execute('INSERT INTO events(case_id, body) VALUES (?, ?)', (f'CASE-{7000 + i % 300}', ROW))
            peak = max(peak, wal_size(db))
        out = {'scenario': name, 'commits': commits, 'page_size': page_size,
               'wal_bytes_at_end': wal_size(db), 'wal_peak_bytes': peak}
        busy, log, ckpt = w.execute('PRAGMA wal_checkpoint(PASSIVE)').fetchone()
        out['passive_while_reader_open'] = {'busy': busy, 'log_frames': log, 'checkpointed_frames': ckpt}
        if held:
            r.execute('COMMIT')
        if spec.get('after') == 'truncate':
            out['truncate_result'] = list(w.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone())
        else:
            w.execute('INSERT INTO events(case_id, body) VALUES (?, ?)', ('CASE-7999', ROW))
            w.execute('PRAGMA wal_checkpoint(PASSIVE)')
            w.execute('INSERT INTO events(case_id, body) VALUES (?, ?)', ('CASE-7999', ROW))
        out['wal_bytes_after_reader_closed'] = wal_size(db)
        out['rows'] = w.execute('SELECT count(*) FROM events').fetchone()[0]
        r.close(); w.close()
        return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true', help='refresh expected.json')
    ap.add_argument('--commits', type=int, default=6000)
    a = ap.parse_args()
    result = {'sqlite_version': sqlite3.sqlite_version, 'scenarios': [run(n, a.commits) for n in SCENARIOS]}
    text = json.dumps(result, indent=2)
    if a.write:
        (HERE / 'expected.json').write_text(text + '\n', encoding='utf-8')
    print(text)


if __name__ == '__main__':
    sys.exit(main())
