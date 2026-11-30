"""Walk the budget ledger through a day of agent runs, then race it. Author: Sandeep Belgavi.

Run: python example.py   (writes nothing; prints JSON matching expected.json)
"""
import json, os, tempfile, threading
import budget

H = 3600


def day_of_runs():
    db = budget.connect()
    out = []
    # Four agent runs touch CASE-4127 for Geetha: the first run, its retry, a re-plan, a later run.
    attempts = [(0, 'run-1', 'CASE-4127:reminder:run-1'), (40, 'run-1', 'CASE-4127:reminder:run-1'),
                (2 * H, 'run-2', 'CASE-4127:reminder:run-2'), (5 * H, 'run-3', 'CASE-4127:reminder:run-3'),
                (9 * H, 'run-4', 'CASE-4131:reminder:run-4'), (25 * H, 'run-5', 'CASE-4127:reminder:run-5')]
    for at, run, key in attempts:
        d = budget.reserve(db, 'customer:geetha', 'reminder_email', at, idempotency_key=key, run_id=run)
        if d.allowed and d.reason == 'reserved':
            budget.settle(db, d.reservation_id)
        out.append({'at_h': round(at / H, 2), 'run': run, **d.for_agent()})
    # Goodwill points are budgeted by value: 30 per 30 days per recipient.
    credits = []
    for at, value in [(0, 20), (H, 15), (2 * H, 10), (31 * 24 * H, 25)]:
        d = budget.reserve(db, 'customer:jenya', 'goodwill_points', at, value=value)
        if d.allowed:
            budget.settle(db, d.reservation_id)
        credits.append({'at_h': round(at / H, 2), 'value': value, **d.for_agent()})
    # An effect that fails after reserving must give its budget back.
    d1 = budget.reserve(db, 'customer:tanishka', 'reminder_email', 0)
    budget.release(db, d1.reservation_id)           # the mail service rejected the message
    d2 = budget.reserve(db, 'customer:tanishka', 'reminder_email', 60)
    d3 = budget.reserve(db, 'customer:tanishka', 'reminder_email', 120)
    d4 = budget.reserve(db, 'customer:tanishka', 'reminder_email', 180)
    released = [d.allowed for d in (d1, d2, d3, d4)]
    return out, credits, released


def race(threads=8):
    """Eight concurrent agent runs try to remind the same customer, with and without the atomic reserve."""
    tmp = tempfile.mkdtemp()
    results = {}
    for mode in ('naive', 'atomic'):
        path = os.path.join(tmp, mode + '.db')
        budget.connect(path).close()
        barrier = threading.Barrier(threads)
        granted = []

        def worker(i):
            db = budget.connect(path, timeout=10)
            if mode == 'naive':
                ok = budget.naive_check_then_act(db, 'customer:hansini', 'reminder_email', 100, before_write=barrier.wait)
            else:
                barrier.wait()
                ok = budget.reserve(db, 'customer:hansini', 'reminder_email', 100, run_id=f'run-{i}').allowed
            granted.append(ok)
            db.close()
        ts = [threading.Thread(target=worker, args=(i,)) for i in range(threads)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        results[mode] = sum(granted)
    return results


if __name__ == '__main__':
    runs, credits, released = day_of_runs()
    print(json.dumps({'reminders': runs, 'goodwill_points': credits, 'release_returns_budget': released, 'race_granted_of_8_limit_2': race()}, indent=1))
