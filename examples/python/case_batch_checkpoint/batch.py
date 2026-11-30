"""A restartable chunked batch that runs an agent step over existing help-desk cases. Author: Sandeep Belgavi.

SQLite (standard library) holds the checkpoint (next item index per run) and the skip log; both commit in one
transaction per chunk. The side effect (tagging the case in the help-desk system) happens in another system that
does not roll back with SQLite, so a crash mid-chunk re-sends it on restart unless each call carries an item key
that the other system de-duplicates. The 'agent' is a deterministic stub; no model is called.
"""
import sqlite3


class Crash(Exception):
    pass


class SkipLimitExceeded(Exception):
    pass


class HelpDesk:
    """Stand-in for the external system. It de-duplicates by Idempotency-Key only when one is sent."""

    def __init__(self):
        self.seen_keys = set()
        self.applied = []

    def tag(self, case_id, action, key=None):
        if key is not None:
            if key in self.seen_keys:
                return False
            self.seen_keys.add(key)
        self.applied.append((case_id, action))
        return True

    def per_case(self):
        out = {}
        for case_id, _ in self.applied:
            out[case_id] = out.get(case_id, 0) + 1
        return out


SCHEMA = """
create table if not exists checkpoint(run_id text primary key, next_index integer not null);
create table if not exists skips(run_id text, case_id text, reason text, primary key(run_id, case_id));
"""


def cases(n):
    """Synthetic cases. Every 97th case has a malformed body that the agent step cannot read."""
    return [{'id': f'CASE-{1000 + i}', 'body': None if i % 97 == 96 else f'Order ORD-{5000 + i}: book arrived damaged'} for i in range(n)]


def agent_step(case):
    if case['body'] is None:
        raise ValueError('case body is empty')
    return 'tag:damaged-item' if 'damaged' in case['body'] else 'tag:other'


def run(db, desk, run_id, items, chunk=50, skip_limit=10, crash_after=None, keyed=True, stats=None):
    """Process items from the last checkpoint. Returns stats; raises Crash or SkipLimitExceeded."""
    db.executescript(SCHEMA)
    stats = stats if stats is not None else {'model_calls': 0, 'effects_written': 0, 'duplicate_effects_prevented': 0}
    row = db.execute('select next_index from checkpoint where run_id=?', (run_id,)).fetchone()
    start = row[0] if row else 0
    done_in_call = 0
    for chunk_start in range(start, len(items), chunk):
        part = items[chunk_start:chunk_start + chunk]
        with db:  # one transaction per chunk: the skip log and the checkpoint commit together
            for case in part:
                if crash_after is not None and done_in_call == crash_after:
                    raise Crash(f'worker died after {done_in_call} items in this attempt')
                done_in_call += 1
                stats['model_calls'] += 1
                try:
                    action = agent_step(case)
                except ValueError as e:
                    db.execute('insert or ignore into skips values (?,?,?)', (run_id, case['id'], str(e)))
                    n = db.execute('select count(*) from skips where run_id=?', (run_id,)).fetchone()[0]
                    if n > skip_limit:
                        raise SkipLimitExceeded(f'{n} skipped items exceed the skip limit of {skip_limit}')
                    continue
                key = f'{run_id}:{case["id"]}:{action}' if keyed else None
                if desk.tag(case['id'], action, key):
                    stats['effects_written'] += 1
                else:
                    stats['duplicate_effects_prevented'] += 1
            db.execute('insert into checkpoint values (?,?) on conflict(run_id) do update set next_index=excluded.next_index',
                       (run_id, chunk_start + len(part)))
    return stats


def run_to_completion(n=500, chunk=50, crash_points=(), keyed=True, skip_limit=10):
    """Run, crash at each given point, restart from the checkpoint, and summarise. Returns a dict of measurements."""
    db = sqlite3.connect(':memory:')
    desk, items = HelpDesk(), cases(n)
    stats = {'model_calls': 0, 'effects_written': 0, 'duplicate_effects_prevented': 0}
    crashes = list(crash_points)
    attempts = 0
    while True:
        attempts += 1
        try:
            stats = run(db, desk, 'nightly-1', items, chunk, skip_limit, crashes.pop(0) if crashes else None, keyed, stats)
            break
        except Crash:
            continue
    per = desk.per_case()
    skipped = db.execute('select count(*) from skips').fetchone()[0]
    return {'items': n, 'chunk': chunk, 'attempts': attempts, 'model_calls': stats['model_calls'],
            'redone_model_calls': stats['model_calls'] - n, 'tags_applied': len(desk.applied),
            'cases_tagged_twice': sum(1 for v in per.values() if v > 1), 'duplicates_prevented_by_key': stats['duplicate_effects_prevented'],
            'skipped': skipped}
