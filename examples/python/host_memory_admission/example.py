"""Admission policies for agent shell commands on one shared host. Author: Sandeep Belgavi.

A 1-second tick simulation with synthetic commands; standard library only. Run: python example.py
Policies: unscheduled, a fixed concurrency cap, and memory-budget admission (optionally with a
per-command limit as backstop and estimates corrected from observed peaks).
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load():
    d = json.loads((HERE / 'fixtures.json').read_text(encoding='utf-8'))
    return d['host_mib'], d['reserve_mib'], d['commands']


def simulate(policy, host_mib, reserve_mib, commands, cap=2, limit_factor=None, correct=False, retry_after=5, max_attempts=3):
    """Return metrics and an event log. A command uses its true peak memory for its whole run (pessimistic)."""
    pending = [dict(c, attempt=1, ready=c['arrive']) for c in commands]
    running, log, observed = [], [], {}
    m = {'completed': 0, 'oom_kills_host': 0, 'killed_by_own_limit': 0, 'failed': 0, 'peak_mib': 0, 'wait_s': 0}
    budget = host_mib - reserve_mib
    t = 0
    while pending or running:
        # finish
        for r in [r for r in running if r['end'] <= t]:
            running.remove(r); m['completed'] += 1
            observed[r['name']] = max(observed.get(r['name'], 0), r['peak'])
            log.append([t, 'done', r['agent'], r['name']])
        # admit in arrival order (FIFO, no overtaking, so a large command is not starved)
        queue = sorted([p for p in pending if p['ready'] <= t], key=lambda p: (p['ready'], p['id']))
        for p in queue:
            est = max(p['estimate'], observed.get(p['name'], 0)) if correct else p['estimate']
            if policy == 'cap' and len(running) >= cap:
                break
            if policy == 'budget' and sum(r['est'] for r in running) + est > budget and running:
                break
            pending.remove(p)
            limit = int(est * limit_factor) if limit_factor else None
            r = dict(p, start=t, end=t + p['duration'], est=est, limit=limit)
            m['wait_s'] += t - p['arrive'] if p['attempt'] == 1 else 0
            if limit is not None and p['peak'] > limit:
                # cgroup memory.max reached: the kernel kills this command only
                m['killed_by_own_limit'] += 1
                log.append([t, 'killed by own limit', p['agent'], p['name'], f"peak {p['peak']} > limit {limit}"])
                observed[p['name']] = max(observed.get(p['name'], 0), p['peak'])
                requeue(p, t, pending, m, log, retry_after, max_attempts)
                continue
            running.append(r)
            log.append([t, 'start', p['agent'], p['name'], f'estimate {est}'])
        used = sum(r['peak'] for r in running)
        m['peak_mib'] = max(m['peak_mib'], used)
        # host out of memory: kill the largest running command (an approximation of the OOM killer's choice)
        while used > host_mib:
            victim = max(running, key=lambda r: (r['peak'], -r['start']))
            running.remove(victim); used -= victim['peak']; m['oom_kills_host'] += 1
            log.append([t, 'host OOM kill', victim['agent'], victim['name'], f'host at {used + victim["peak"]} MiB'])
            requeue(victim, t, pending, m, log, retry_after, max_attempts)
        t += 1
        if t > 10000:
            raise RuntimeError('did not converge')
    m['makespan_s'] = t - 1
    return m, log


def requeue(p, t, pending, m, log, retry_after, max_attempts):
    if p['attempt'] >= max_attempts:
        m['failed'] += 1; log.append([t, 'gave up', p['agent'], p['name']]); return
    pending.append(dict(p, attempt=p['attempt'] + 1, ready=t + retry_after))


def summary():
    host, reserve, cmds = load()
    runs = {
        'unscheduled': simulate('none', host, reserve, cmds),
        'cap_2': simulate('cap', host, reserve, cmds, cap=2),
        'cap_4': simulate('cap', host, reserve, cmds, cap=4),
        'budget': simulate('budget', host, reserve, cmds),
        'budget_limit_corrected': simulate('budget', host, reserve, cmds, limit_factor=1.5, correct=True),
    }
    return {'host_mib': host, 'reserve_mib': reserve, 'commands': len(cmds),
            'runs': {k: v[0] for k, v in runs.items()}, 'logs': {k: v[1] for k, v in runs.items()}}


if __name__ == '__main__':
    s = summary()
    print(json.dumps({k: s[k] for k in ('host_mib', 'reserve_mib', 'commands', 'runs')}, indent=1))
