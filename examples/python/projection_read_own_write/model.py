"""Read-your-own-write through a lagging CQRS projection: an original teaching model. Author: Sandeep Belgavi.

An agent at Belgavi's Book Store records a return for a help-desk case (a command on the write side), then reads the
case view (a projection) to decide what to tell the customer. The projection applies events in order, one at a time,
after a transport delay, and can stall. The model replays a stream of such turns under four read strategies and
counts stale decisions, duplicate commands, waits and fallbacks. Every number is a synthetic draw from a seeded
generator; nothing here is a measurement of a real event store.
"""
import math

VERSION = '2026-11-18.1'
STRATEGIES = ('read_immediately', 'wait_for_position', 'read_write_model')
ON_TIMEOUT = ('write_model', 'report_pending', 'act_on_stale')
TRACE_LIMIT = 60
LIMITS = ('One writer stream, one in-order projector, one read per turn. A stale read always leads the agent to '
          're-plan and resend the command; real agents may do something else. Delays are synthetic draws.')
BASE = {'strategy': 'read_immediately', 'turns': 40, 'interarrival_ms': 50, 'apply_ms': 30, 'base_delay_ms': 20,
        'jitter_ms': 100, 'stall_at_turn': 0, 'stall_ms': 1500, 'think_ms': 100, 'poll_ms': 50, 'timeout_ms': 1000,
        'on_timeout': 'write_model', 'dedupe': 'no', 'seed': 18}
PRESETS = {
    'read_immediately': {},
    'read_immediately_dedupe': {'dedupe': 'yes'},
    'read_immediately_backlog': {'apply_ms': 70},
    'wait_for_position': {'strategy': 'wait_for_position'},
    'wait_backlog': {'strategy': 'wait_for_position', 'apply_ms': 70},
    'wait_stall_write_model': {'strategy': 'wait_for_position', 'stall_at_turn': 20},
    'wait_stall_report_pending': {'strategy': 'wait_for_position', 'stall_at_turn': 20, 'on_timeout': 'report_pending'},
    'wait_stall_act_on_stale': {'strategy': 'wait_for_position', 'stall_at_turn': 20, 'on_timeout': 'act_on_stale'},
    'read_write_model': {'strategy': 'read_write_model', 'stall_at_turn': 20},
}


def rng(seed):
    """mulberry32, identical to the browser lab so both produce the same draws."""
    a = seed & 0xFFFFFFFF

    def imul(x, y):
        return (x * y) & 0xFFFFFFFF

    def nxt():
        nonlocal a
        a = (a + 0x6D2B79F5) & 0xFFFFFFFF
        t = imul(a ^ (a >> 15), 1 | a)
        t = ((t + imul(t ^ (t >> 7), 61 | t)) & 0xFFFFFFFF) ^ t
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296
    return nxt


def _int(p, k, lo, hi):
    v = p[k]
    if isinstance(v, bool) or not isinstance(v, int):
        raise ValueError(k + ' must be a whole number')
    if not lo <= v <= hi:
        raise ValueError(f'{k} must be between {lo} and {hi}')


def validate(p):
    if p['strategy'] not in STRATEGIES:
        raise ValueError('strategy must be read_immediately, wait_for_position or read_write_model')
    if p['on_timeout'] not in ON_TIMEOUT:
        raise ValueError('on_timeout must be write_model, report_pending or act_on_stale')
    if p['dedupe'] not in ('yes', 'no'):
        raise ValueError('dedupe must be yes or no')
    _int(p, 'turns', 1, 200)
    _int(p, 'interarrival_ms', 0, 5000)
    _int(p, 'apply_ms', 0, 5000)
    _int(p, 'base_delay_ms', 0, 10000)
    _int(p, 'jitter_ms', 0, 10000)
    _int(p, 'stall_at_turn', 0, 200)
    _int(p, 'stall_ms', 0, 60000)
    _int(p, 'think_ms', 0, 10000)
    _int(p, 'poll_ms', 10, 5000)
    _int(p, 'timeout_ms', 0, 60000)
    _int(p, 'seed', 0, 1000000)


def run(p):
    validate(p)
    r = rng(p['seed'])
    finished_prev = 0
    turns = []
    for i in range(p['turns']):
        written = i * p['interarrival_ms']
        delay = p['base_delay_ms'] + math.floor(r() * (p['jitter_ms'] + 1))
        start = max(written + delay, finished_prev)
        stalled = p['stall_at_turn'] == i + 1
        if stalled:
            start += p['stall_ms']
        applied = start + p['apply_ms']
        finished_prev = applied
        turns.append({'turn': i + 1, 'position': i + 1, 'written_ms': written, 'applied_ms': applied, 'stalled': stalled})
    m = {'strategy': p['strategy'], 'stale_decisions': 0, 'duplicate_effects': 0, 'duplicates_suppressed': 0,
         'timeouts': 0, 'pending_replies': 0, 'write_model_reads': 0, 'correct_replies': 0,
         'mean_wait_ms': 0, 'max_wait_ms': 0, 'max_projection_lag_ms': 0}
    rows, trace, waits = [], [], []

    def note(text):
        if len(trace) < TRACE_LIMIT:
            trace.append(text)

    for t in turns:
        read = t['written_ms'] + p['think_ms']
        lag = t['applied_ms'] - t['written_ms']
        m['max_projection_lag_ms'] = max(m['max_projection_lag_ms'], lag)
        waited = 0
        if p['strategy'] == 'read_write_model':
            outcome = 'read the write model'
            m['write_model_reads'] += 1
        elif p['strategy'] == 'read_immediately':
            outcome = 'fresh' if t['applied_ms'] <= read else 'stale'
        else:
            if t['applied_ms'] <= read:
                outcome = 'fresh'
            else:
                k = math.ceil((t['applied_ms'] - read) / p['poll_ms'])
                if k * p['poll_ms'] <= p['timeout_ms']:
                    waited = k * p['poll_ms']
                    outcome = 'fresh after wait'
                else:
                    waited = (p['timeout_ms'] // p['poll_ms']) * p['poll_ms']
                    m['timeouts'] += 1
                    if p['on_timeout'] == 'write_model':
                        outcome = 'timeout, read the write model'
                        m['write_model_reads'] += 1
                    elif p['on_timeout'] == 'report_pending':
                        outcome = 'timeout, told the customer it is pending'
                        m['pending_replies'] += 1
                    else:
                        outcome = 'stale'
        if outcome == 'stale':
            m['stale_decisions'] += 1
            if p['dedupe'] == 'yes':
                m['duplicates_suppressed'] += 1
                effect = 'resent, suppressed by the write side'
            else:
                m['duplicate_effects'] += 1
                effect = 'resent, second return recorded'
        else:
            effect = 'none'
            if 'pending' not in outcome:
                m['correct_replies'] += 1
        waits.append(waited)
        rows.append({'turn': t['turn'], 'written_ms': t['written_ms'], 'applied_ms': t['applied_ms'], 'read_ms': read,
                     'waited_ms': waited, 'outcome': outcome, 'duplicate': effect})
        note(f"turn {t['turn']}: command at {t['written_ms']} ms is position {t['position']}; projection applies it at "
             f"{t['applied_ms']} ms{' after a stall' if t['stalled'] else ''}; agent reads at {read} ms; {outcome}"
             f"{'' if waited == 0 else f' (waited {waited} ms)'}; duplicate: {effect}")
    m['mean_wait_ms'] = math.floor(sum(waits) / len(waits) * 10 + 0.5) / 10
    m['max_wait_ms'] = max(waits)
    return {'model_version': VERSION, 'metrics': m, 'rows': rows, 'trace': trace, 'limits': LIMITS}


def run_preset(name):
    p = dict(BASE)
    p.update(PRESETS[name])
    return run(p)
