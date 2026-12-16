"""Error-span alerts before and after failed turns start carrying error status.

Author: Sandeep Belgavi

A synthetic hourly model. A fixed number of agent turns per hour fail at a fixed
rate, and a smaller share produce an API error span. As an ASSUMPTION of the
model (not a description of any product), before the upgrade only the API errors
carry error status; after it, every failed turn does too. An optional incident
adds extra failed turns. Three alert rules are compared:

- static:  baseline = mean error spans over the first `baselineHours` hours
- rolling: baseline = mean of the previous `baselineHours` hours
- bytype:  API errors and failed turns are separate series (grouped by error
           type); a new series learns for `baselineHours` hours before alerting

This is the same model as the lab at
https://aicassindra.com/labs/observability/error_span_alert_rebaseline.html,
ported line for line from its JavaScript. No telemetry is read.
"""
from __future__ import annotations

import json
import math
import sys

DEFAULTS = {'turnsPerHour': 2000, 'failedPerMille': 30, 'apiErrorPerMille': 5, 'hours': 48, 'upgradeAt': 24,
            'factorPct': 50, 'mode': 'static', 'baselineHours': 6, 'incidentAt': 36, 'incidentHours': 3,
            'incidentPerMille': 30}


def _int(v, name, lo, hi):
    if isinstance(v, bool) or not isinstance(v, int) or v < lo or v > hi:
        raise ValueError(f'{name} must be an integer from {lo} to {hi}')
    return v


def _jsround(x):
    """Math.round for the non-negative values used here."""
    return math.floor(x + 0.5)


def _mean(a):
    return sum(a) / len(a) if a else 0


def spanalert(inp: dict) -> dict:
    p = {**DEFAULTS, **inp}
    turns = _int(p['turnsPerHour'], 'Turns per hour', 10, 100000)
    fail_pm = _int(p['failedPerMille'], 'Failed turns per 1,000', 0, 500)
    api_pm = _int(p['apiErrorPerMille'], 'API error spans per 1,000 turns', 0, 500)
    hours = _int(p['hours'], 'Hours shown', 6, 96)
    upgrade_at = _int(p['upgradeAt'], 'Upgrade at hour (0 = never)', 0, 96)
    factor = _int(p['factorPct'], 'Alert when above baseline by (percent)', 1, 1000)
    mode = p['mode']
    if mode not in ('static', 'rolling', 'bytype'):
        raise ValueError('Alert rule must be one of static, rolling, bytype')
    window = _int(p['baselineHours'], 'Baseline window (hours)', 1, 48)
    inc_at = _int(p['incidentAt'], 'Incident at hour (0 = none)', 0, 96)
    inc_len = _int(p['incidentHours'], 'Incident length (hours)', 1, 24)
    inc_pm = _int(p['incidentPerMille'], 'Extra failed turns per 1,000 in the incident', 0, 500)
    if upgrade_at > hours or inc_at > hours:
        raise ValueError('Upgrade and incident hours must fall inside the hours shown')
    rows = []
    for h in range(1, hours + 1):
        upgraded = upgrade_at > 0 and h >= upgrade_at
        incident = inc_at > 0 and inc_pm > 0 and inc_at <= h < inc_at + inc_len
        failed = _jsround(turns * (fail_pm + (inc_pm if incident else 0)) / 1000)
        api = _jsround(turns * api_pm / 1000)
        turn_err = failed if upgraded else 0
        rows.append({'hour': h, 'upgraded': upgraded, 'incident': incident, 'failed': failed, 'api': api,
                     'turnErr': turn_err, 'errorSpans': api + turn_err})
    static_base = _mean([r['errorSpans'] for r in rows if r['hour'] <= window])
    alerts = []
    k = 1 + factor / 100
    for r in rows:
        fired = False
        if r['hour'] <= window:
            pass
        elif mode == 'static':
            fired = r['errorSpans'] > static_base * k
        elif mode == 'rolling':
            prev = [x['errorSpans'] for x in rows if r['hour'] - window <= x['hour'] < r['hour']]
            fired = r['errorSpans'] > _mean(prev) * k
        else:
            api_prev = [x['api'] for x in rows if r['hour'] - window <= x['hour'] < r['hour']]
            turn_hist = [x for x in rows if x['hour'] < r['hour'] and x['upgraded']]
            turn_prev = [x['turnErr'] for x in turn_hist[-window:]]
            turn_ready = len(turn_hist) >= window
            api_fire = r['api'] > _mean(api_prev) * k
            turn_fire = turn_ready and r['upgraded'] and r['turnErr'] > _mean(turn_prev) * k
            fired = api_fire or turn_fire
        alerts.append({'hour': r['hour'], 'fired': fired, 'incident': r['incident']})
    fired = [a for a in alerts if a['fired']]
    false_alerts = sum(1 for a in fired if not a['incident'])
    detected = next((a for a in alerts if a['incident'] and a['fired']), None)
    missed = inc_at > 0 and inc_pm > 0 and detected is None
    if missed:
        outcome = 'incident_missed'
    elif false_alerts > 0:
        outcome = 'false_alerts'
    elif inc_at > 0 and inc_pm > 0:
        outcome = 'incident_caught'
    else:
        outcome = 'quiet'
    before = next((r for r in rows if not r['upgraded']), None)
    after = next((r for r in rows if r['upgraded'] and not r['incident']), None)
    return {'outcome': outcome, 'hoursFired': [a['hour'] for a in fired], 'falseAlerts': false_alerts,
            'detectedAt': detected['hour'] if detected else 0, 'delay': detected['hour'] - inc_at if detected else -1,
            'missed': missed, 'staticBaseline': _jsround(static_base * 10) / 10,
            'beforeErrorSpans': before['errorSpans'] if before else None,
            'afterErrorSpans': after['errorSpans'] if after else None}


SCENARIOS = {
    'static': {}, 'rolling': {'mode': 'rolling'}, 'bytype': {'mode': 'bytype'},
    'static_no_incident': {'incidentPerMille': 0}, 'bytype_no_incident': {'mode': 'bytype', 'incidentPerMille': 0},
    'static_no_upgrade': {'upgradeAt': 0}, 'rolling_12h_incident': {'mode': 'rolling', 'incidentAt': 34, 'incidentHours': 12},
    'bytype_incident_while_learning': {'mode': 'bytype', 'incidentAt': 26},
    'bytype_learning_2h_window': {'mode': 'bytype', 'incidentAt': 26, 'baselineHours': 2},
}


def main(argv):
    rows = {name: spanalert(o) for name, o in SCENARIOS.items()}
    if '--json' in argv:
        print(json.dumps(rows, indent=1))
        return 0
    for name, r in rows.items():
        hrs = r['hoursFired']
        shown = (f"{hrs[0]}-{hrs[-1]}" if len(hrs) > 6 and hrs == list(range(hrs[0], hrs[-1] + 1)) else ','.join(map(str, hrs))) or 'none'
        print(f"{name:32} {r['outcome']:16} fired {shown:20} false {r['falseAlerts']:2}  detected {r['detectedAt'] or '-'}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
