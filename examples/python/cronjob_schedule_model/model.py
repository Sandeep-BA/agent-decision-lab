"""A rule model of the Kubernetes CronJob controller's start decision. Author: Sandeep Belgavi.

Follows pkg/controller/cronjob (mostRecentScheduleTime, nextScheduleTime, syncCronJob) at Kubernetes v1.37.2
for a schedule of every N minutes. Times are whole seconds from the CronJob's creation. The site's JavaScript
port (labs/_shared/daily-20261108-model.js) must return the same rows, metrics and trace for every preset.
"""
import bisect
import re

DIGITS = re.compile('[0-9]+')
POLICIES = ('Allow', 'Forbid', 'Replace')
BASE = {'interval': 1, 'deadline': -1, 'policy': 'Allow', 'duration': 0, 'lag': 0, 'horizon': 150}
PRESETS = {
    'controller_down_no_deadline': {'fields': dict(BASE), 'events': 'down 30 142'},
    'controller_down_deadline_200': {'fields': dict(BASE, deadline=200), 'events': 'down 30 142'},
    'hourly_down_two_days': {'fields': dict(BASE, interval=60, horizon=4440), 'events': 'down 1500 4380'},
    'forbid_long_job': {'fields': dict(BASE, interval=5, duration=12, policy='Forbid', horizon=40), 'events': ''},
    'forbid_with_deadline': {'fields': dict(BASE, interval=5, duration=12, policy='Forbid', deadline=60, horizon=40), 'events': ''},
    'replace_long_job': {'fields': dict(BASE, interval=5, duration=12, policy='Replace', horizon=40), 'events': ''},
    'allow_overlap': {'fields': dict(BASE, interval=5, duration=12, horizon=40), 'events': ''},
    'deadline_below_lag': {'fields': dict(BASE, interval=5, deadline=5, lag=15, horizon=30), 'events': ''},
    'suspended_then_resumed': {'fields': dict(BASE, horizon=220), 'events': 'suspend 10 200'},
}
RULES = {'interval': (1, 1440), 'deadline': (-1, 1000000), 'duration': (0, 100000), 'lag': (0, 3600), 'horizon': (1, 20000)}


def clock(s):
    return f'{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}'


def parse(text):
    out = []
    for n, raw in enumerate(str(text or '').splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        p = line.split()
        if len(p) != 3 or p[0] not in ('down', 'suspend') or not DIGITS.fullmatch(p[1]) or not DIGITS.fullmatch(p[2]):
            raise ValueError(f'Line {n}: expected down START END or suspend START END in whole minutes.')
        a, b = int(p[1]), int(p[2])
        if b <= a or b > 20000:
            raise ValueError(f'Line {n}: END must be after START and at most 20000.')
        out.append((p[0], a * 60, b * 60))
    return out


def check(fields):
    f = dict(BASE, **fields)
    if f['policy'] not in POLICIES:
        raise ValueError('policy must be Allow, Forbid or Replace.')
    for k, (lo, hi) in RULES.items():
        v = f[k]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v != int(v) or v < lo or v > hi:
            raise ValueError(f'{k} must be a whole number from {lo} to {hi}.')
        f[k] = int(v)
    return f


def run(fields, events):
    f = check(fields)
    windows = parse(events)
    I, D, pol, dur, lag, H = f['interval'] * 60, f['deadline'], f['policy'], f['duration'] * 60, f['lag'], f['horizon'] * 60
    down = [(a, b) for k, a, b in windows if k == 'down']
    susp = [(a, b) for k, a, b in windows if k == 'suspend']
    is_down = lambda t: any(a <= t < b for a, b in down)
    is_susp = lambda t: any(a <= t < b for a, b in susp)
    trace = [f'Setup: every {f["interval"]} min, startingDeadlineSeconds {"not set" if D < 0 else D}, concurrencyPolicy {pol}, '
             f'job runs {f["duration"]} min, controller acts {lag} s after each scheduled time, horizon {f["horizon"]} min, '
             f'{len(down)} downtime and {len(susp)} suspension window(s).']
    # Sync points: each scheduled time plus lag, the end of each downtime or suspension, and each job completion.
    syncs = {k * I + lag for k in range(1, H // I + 1) if k * I + lag <= H}
    syncs |= {b for a, b in down + susp if b <= H}
    rows, active, started, jobs = [], [], {}, []
    last = None
    st = {'warnings': 0, 'misses': 0, 'forbidSkips': 0, 'replaced': 0, 'maxConcurrent': 0}

    def row(t, event, sched, detail):
        rows.append({'n': len(rows) + 1, 'at': clock(t), 'event': event, 'scheduled': clock(sched) if sched is not None else '-', 'detail': detail})
        trace.append(f'{clock(t)} {event}: {detail}')

    queue = sorted(syncs)
    i = 0
    while i < len(queue):
        now = queue[i]
        i += 1
        if is_down(now):
            continue
        for j in [j for j in active if j['end'] <= now]:
            active.remove(j)
            if j['end'] > j['start']:
                    row(now, 'SawCompletedJob', j['sched'], f'job for {clock(j["sched"])} finished; {len(active)} still active')
        if is_susp(now):
            continue
        earliest = last if last is not None else 0
        if D >= 0 and now - D > earliest:
            earliest = now - D
        t1 = (earliest // I + 1) * I
        if now < t1:
            continue
        if now < t1 + I:
            most, n = t1, 1
        else:
            n = (now - t1) // I + 1
            most = t1 + (n - 1) * I
            if n > 100:
                st['warnings'] += 1
                row(now, 'TooManyMissedTimes', most, f'{n} missed start times counted since {clock(earliest)}; only {clock(most)} can still start')
        if D >= 0 and most + D < now:
            st['misses'] += 1
            row(now, 'MissSchedule', most, f'{clock(most)} plus {D} s is before now; skipped')
            continue
        if last == most:
            continue
        if pol == 'Forbid' and active:
            st['forbidSkips'] += 1
            row(now, 'JobAlreadyActive', most, 'previous job still running; lastScheduleTime stays ' + (clock(last) if last is not None else 'unset'))
            continue
        if pol == 'Replace':
            for j in list(active):
                active.remove(j)
                j['replaced'] = True
                st['replaced'] += 1
                row(now, 'SuccessfulDelete', j['sched'], f'deleted the running job for {clock(j["sched"])} (Replace)')
        end = now + dur if dur > 0 else now
        job = {'sched': most, 'start': now, 'end': end, 'replaced': False}
        active.append(job)
        jobs.append(job)
        started[most] = now
        last = most
        st['maxConcurrent'] = max(st['maxConcurrent'], len(active))
        late = now - most
        row(now, 'SuccessfulCreate', most, f'job for {clock(most)} created {late} s after its time' + (f' ({n} start times were due; the earlier ones never run)' if n > 1 else ''))
        if end <= H and end not in syncs:
            syncs.add(end)
            bisect.insort(queue, end)
    due = (H - lag) // I
    ran = len(started)
    late_starts = sum(1 for s, t in started.items() if t - s > lag)
    completed = sum(1 for j in jobs if not j['replaced'] and j['end'] <= H)
    verdict = ('every scheduled time started a job' if ran == due else
               f'{due - ran} of {due} scheduled times never started a job')
    if st['replaced']:
        verdict += f'; {st["replaced"]} job(s) were deleted before they finished'
    metrics = {'verdict': verdict, 'due': due, 'started': ran, 'startedLate': late_starts, 'completed': completed, 'neverStarted': due - ran,
               'tooManyMissedWarnings': st['warnings'], 'missScheduleEvents': st['misses'], 'forbidSkips': st['forbidSkips'],
               'replacedJobs': st['replaced'], 'maxConcurrent': st['maxConcurrent'],
               'lastScheduleTime': clock(last) if last is not None else 'unset'}
    trace.append(f'Summary: {ran} of {due} scheduled times started a job, {late_starts} late, {completed} finished; '
                 f'{st["warnings"]} TooManyMissedTimes, {st["misses"]} MissSchedule, {st["replaced"]} replaced. Verdict: {verdict}.')
    return {'rows': rows, 'metrics': metrics, 'trace': trace}


def run_preset(name, **over):
    p = PRESETS[name]
    fields = dict(p['fields'], **{k: v for k, v in over.items() if k != 'events'})
    return run(fields, over.get('events', p['events']))
