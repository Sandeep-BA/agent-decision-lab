"""Agent proposals waiting for human review, with or without a WIP limit.

Author: Sandeep Belgavi

A deterministic minute-by-minute model. An agent turns arriving cases into
proposals after `plan_minutes`; identical reviewers take the oldest proposal and
spend `review_minutes` on it, or discard it in `check_minutes` if it is older
than `ttl_minutes`. A WIP limit counts proposals being planned, waiting and in
review; when it is reached the agent defers the case (keeps it as a case) or
drops it to manual handling.

This is the same model as the lab at
https://aicassindra.com/labs/system_design/agent_review_queue_wip_limit.html,
ported line for line from its JavaScript. Synthetic data only.
"""
from __future__ import annotations

import json
import math
import sys

DEFAULTS = {'agentRate': 60, 'reviewers': 3, 'reviewMinutes': 4, 'wipLimit': 0, 'ttlMinutes': 60,
            'hours': 8, 'checkMinutes': 1, 'planMinutes': 5, 'policy': 'defer'}


def _int(v, name, lo, hi):
    if isinstance(v, bool) or not isinstance(v, int) or v < lo or v > hi:
        raise ValueError(f'{name} must be an integer from {lo} to {hi}')
    return v


def pct(values, p):
    """Nearest-rank percentile."""
    if not values:
        return 0
    s = sorted(values)
    k = max(1, math.ceil(p / 100 * len(s)))
    return s[k - 1]


def _r1(x):
    """Round half away from zero to one decimal, like Math.round(x*10)/10 for positive x."""
    return math.floor(x * 10 + 0.5) / 10


def reviewq(inp: dict) -> dict:
    p = {**DEFAULTS, **inp}
    rate = _int(p['agentRate'], 'Agent proposals per hour', 1, 600)
    reviewers = _int(p['reviewers'], 'Reviewers', 1, 50)
    minutes = _int(p['reviewMinutes'], 'Minutes per review', 1, 240)
    wip = _int(p['wipLimit'], 'WIP limit (0 = none)', 0, 5000)
    ttl = _int(p['ttlMinutes'], 'Proposal valid for (minutes)', 1, 1440)
    hours = _int(p['hours'], 'Shift length (hours)', 1, 24)
    check = _int(p['checkMinutes'], 'Minutes to discard a stale proposal', 0, 60)
    plan = _int(p['planMinutes'], 'Agent minutes to plan one case', 0, 120)
    policy = p['policy']
    if policy not in ('defer', 'drop'):
        raise ValueError('Policy when the queue is full must be one of defer, drop')
    T = hours * 60
    acc = 0.0
    next_id = 1
    max_queue = max_deferred = 0
    queue, deferred, planning = [], [], []
    free = [0] * reviewers
    waits = []
    created = approved = expired = dropped = busy = 0
    for t in range(T):
        acc += rate / 60
        while acc >= 1 - 1e-9:
            acc -= 1
            deferred.append({'caseAt': t})
        while planning and planning[0]['ready'] <= t:
            c = planning.pop(0)
            queue.append({'id': next_id, 'created': t, 'caseAt': c['caseAt']})
            next_id += 1
            created += 1
        in_review = sum(1 for f in free if f > t)
        room = math.inf if wip == 0 else wip - (len(queue) + in_review + len(planning))
        while deferred and room > 0:
            c = deferred.pop(0)
            room -= 1
            if plan == 0:
                queue.append({'id': next_id, 'created': t, 'caseAt': c['caseAt']})
                next_id += 1
                created += 1
            else:
                planning.append({'ready': t + plan, 'caseAt': c['caseAt']})
        if deferred and policy == 'drop':
            dropped += len(deferred)
            deferred.clear()
        max_deferred = max(max_deferred, len(deferred))
        for r in range(reviewers):
            while free[r] <= t and queue:
                pr = queue.pop(0)
                age = t - pr['created']
                if age > ttl:
                    expired += 1
                    free[r] = t + check
                    busy += check
                    if check > 0:
                        break
                    continue
                approved += 1
                waits.append(age)
                free[r] = t + minutes
                busy += minutes
                break
        max_queue = max(max_queue, len(queue))
    capacity = _r1(reviewers * 60 / minutes)
    if capacity == int(capacity):
        capacity = int(capacity)
    waiting, unmade = len(queue), len(deferred)
    util = _r1(min(busy, reviewers * T) / (reviewers * T) * 100)
    if expired > 0:
        outcome = 'stale_proposals'
    elif dropped > 0:
        outcome = 'cases_dropped'
    elif util < 90 and rate > capacity:
        outcome = 'reviewers_starved'
    elif waiting > capacity:
        outcome = 'queue_growing'
    else:
        outcome = 'fresh_reviews'
    return {'outcome': outcome, 'capacityPerHour': capacity, 'created': created, 'approved': approved,
            'expired': expired, 'dropped': dropped, 'waiting': waiting, 'unmade': unmade,
            'maxQueue': max_queue, 'maxDeferred': max_deferred, 'p50Wait': pct(waits, 50),
            'p90Wait': pct(waits, 90), 'maxWait': max(waits) if waits else 0,
            'wastedMinutes': expired * check, 'utilization': util}


SCENARIOS = {
    'no_limit': {}, 'wip_12': {'wipLimit': 12}, 'wip_12_drop': {'wipLimit': 12, 'policy': 'drop'},
    'wip_8': {'wipLimit': 8}, 'wip_6': {'wipLimit': 6}, 'wip_3': {'wipLimit': 3},
    'agent_40_per_hour': {'agentRate': 40}, 'valid_4_hours': {'ttlMinutes': 240}, 'free_discard': {'checkMinutes': 0},
}


def main(argv):
    rows = {name: reviewq(o) for name, o in SCENARIOS.items()}
    if '--json' in argv:
        print(json.dumps(rows, indent=1))
        return 0
    for name, r in rows.items():
        print(f"{name:18} {r['outcome']:17} approved {r['approved']:3} expired {r['expired']:3} "
              f"p50 wait {r['p50Wait']:3} min  utilization {r['utilization']:5}%  held {r['unmade']:3}  dropped {r['dropped']:3}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
