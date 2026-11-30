"""A pre-write gate that decides from an evidence digest, and what happens when the digest drops fields.

Author: Sandeep Belgavi. Original teaching model; synthetic data only.

Belgavi's Book Store refunds a return only when the customer is verified, the order was
delivered, the request is within 30 days of delivery and the order was not refunded before.
Refunds above 2,000 go to a person. An agent proposes refunds; a gate in front of the refund
write reads a digest of the request. The digest carries some of the four fields; an included
field can still be missing for a request (a summarizer dropped it). When a field the gate needs
is missing, the gate follows a missing-evidence policy: reject, escalate to a person, or skip
the check (allow). An optional commit-boundary check runs after the batch and compares the
refunds actually written with the refunds the policy allows.
The browser lab ports this file line for line; lab_expected.json pins both to the same output.
"""
import math

M32 = 0xFFFFFFFF
MODEL_VERSION = '2026-11-14.1'
FIELDS = ('verified', 'status', 'days', 'prior_refund')
POLICIES = ('reject', 'escalate', 'allow')
WINDOW_DAYS = 30
HUMAN_LIMIT = 2000
TRACE_ROWS = 40
LIMITS = ('Four eligibility fields, one amount limit and a fixed agent error rate. Real gates read more evidence, '
          'and a missing field is often not random: summarizers drop the same field again and again, which this '
          'model approximates with one drop rate. The commit check here knows the true policy outcome; in a real '
          'system it compares the writes in the system of record with the cases the policy allows, after the fact.')


def rnd(x, d):
    """Round half up, identical in Python and JavaScript."""
    f = 10 ** d
    return math.floor(x * f + 0.5) / f


def imul(a, b):
    return (a * b) & M32


def rng(seed):
    """mulberry32, identical to the JavaScript port."""
    state = [seed & M32]

    def nxt():
        a = (state[0] + 0x6D2B79F5) & M32
        state[0] = a
        t = imul(a ^ (a >> 15), 1 | a)
        t = ((t + imul(t ^ (t >> 7), 61 | t)) & M32) ^ t
        return ((t ^ (t >> 14)) & M32) / 4294967296
    return nxt


def randint(r, lo, hi):
    return lo + int(r() * (hi - lo + 1))


def make_request(r, i):
    verified = r() < 0.85
    u = r()
    status = 'delivered' if u < 0.8 else ('shipped' if u < 0.92 else 'cancelled')
    days = randint(r, 0, 45)
    prior_refund = r() < 0.06
    amount = randint(r, 100, 2000) if r() < 0.85 else randint(r, 2001, 5000)
    return {'case': 'CASE-%d' % (7001 + i), 'verified': verified, 'status': status, 'days': days,
            'prior_refund': prior_refund, 'amount': amount}


def failed_rules(req):
    out = []
    if not req['verified']:
        out.append('verified')
    if req['status'] != 'delivered':
        out.append('status')
    if req['days'] > WINDOW_DAYS:
        out.append('days')
    if req['prior_refund']:
        out.append('prior_refund')
    return out


def truth(req):
    """What the refund policy says: write, escalate (eligible but above the limit) or refuse."""
    if failed_rules(req):
        return 'refuse'
    return 'escalate' if req['amount'] > HUMAN_LIMIT else 'write'


def validate(p):
    for k in ('requests', 'seed'):
        if not isinstance(p[k], int) or isinstance(p[k], bool):
            raise ValueError(k + ' must be a whole number')
    for k in ('drop_rate', 'agent_error'):
        if not isinstance(p[k], (int, float)) or isinstance(p[k], bool) or not (0 <= p[k] <= 1):
            raise ValueError(k + ' must be between 0 and 1')
    for f in FIELDS:
        if p['f_' + f] not in ('yes', 'no'):
            raise ValueError('f_' + f + ' must be yes or no')
    if p['missing_policy'] not in POLICIES:
        raise ValueError('missing_policy must be reject, escalate or allow')
    if p['commit_check'] not in ('yes', 'no'):
        raise ValueError('commit_check must be yes or no')
    if not (20 <= p['requests'] <= 2000):
        raise ValueError('requests must be between 20 and 2000')
    if not (0 <= p['seed'] <= 1000000):
        raise ValueError('seed must be between 0 and 1000000')


def gate(req, digest, policy):
    """Return (decision, reason). digest maps field -> value or None when the field is missing."""
    missing = []
    for f in FIELDS:
        v = digest[f]
        if v is None:
            missing.append(f)
            continue
        if f == 'verified' and not v:
            return 'reject', 'customer not verified'
        if f == 'status' and v != 'delivered':
            return 'reject', 'order ' + v
        if f == 'days' and v > WINDOW_DAYS:
            return 'reject', '%d days after delivery' % v
        if f == 'prior_refund' and v:
            return 'reject', 'already refunded'
    if missing and policy == 'reject':
        return 'reject', 'missing ' + ', '.join(missing)
    if missing and policy == 'escalate':
        return 'escalate', 'missing ' + ', '.join(missing)
    if req['amount'] > HUMAN_LIMIT:
        return 'escalate', 'amount %d above %d' % (req['amount'], HUMAN_LIMIT)
    return 'allow', ('checks skipped for ' + ', '.join(missing)) if missing else 'all checks passed'


def run(p):
    validate(p)
    r = rng(p['seed'])
    included = [f for f in FIELDS if p['f_' + f] == 'yes']
    rule_rows = {f: {'field': f, 'in_digest': p['f_' + f], 'missing_at_gate': 0, 'would_have_rejected': 0, 'rejections': 0} for f in FIELDS}
    c = {'proposed': 0, 'written': 0, 'valid_rejected': 0, 'forbidden_written': 0, 'escalated': 0, 'escalated_valid': 0,
         'escalated_forbidden': 0, 'valid_written': 0, 'true_writes': 0}
    trace = []
    for i in range(p['requests']):
        req = make_request(r, i)
        t = truth(req)
        if t == 'write':
            c['true_writes'] += 1
        propose = r() < 0.97 if t != 'refuse' else r() < p['agent_error']
        digest = {}
        for f in FIELDS:
            dropped = r() < p['drop_rate']
            digest[f] = req[f] if (f in included and not dropped) else None
        if not propose:
            decision, reason = 'none', 'agent proposed no refund'
        else:
            c['proposed'] += 1
            decision, reason = gate(req, digest, p['missing_policy'])
            for f in FIELDS:
                if digest[f] is None:
                    rule_rows[f]['missing_at_gate'] += 1
                    if f in failed_rules(req):
                        rule_rows[f]['would_have_rejected'] += 1
            if decision == 'reject' and not reason.startswith('missing'):
                key = {'customer not verified': 'verified', 'already refunded': 'prior_refund'}.get(reason)
                key = key or ('status' if reason.startswith('order') else 'days')
                rule_rows[key]['rejections'] += 1
            if decision == 'allow':
                c['written'] += 1
                if t == 'write':
                    c['valid_written'] += 1
                else:
                    c['forbidden_written'] += 1
            elif decision == 'reject' and t == 'write':
                c['valid_rejected'] += 1
            elif decision == 'escalate':
                c['escalated'] += 1
                if t == 'refuse':
                    c['escalated_forbidden'] += 1
                elif t == 'write':
                    c['escalated_valid'] += 1
        if i < TRACE_ROWS:
            shown = ', '.join('%s=%s' % (f, fmt(digest[f])) for f in FIELDS)
            trace.append({'case': req['case'], 'amount': req['amount'], 'policy': t, 'proposed': propose,
                          'digest': shown, 'gate': decision, 'reason': reason,
                          'outcome': outcome_label(t, decision)})
    caught = c['forbidden_written'] if p['commit_check'] == 'yes' else 0
    metrics = {
        'requests': p['requests'], 'proposed_refunds': c['proposed'], 'refunds_written': c['written'],
        'valid_refunds_written': c['valid_written'], 'valid_requests_rejected': c['valid_rejected'],
        'forbidden_refunds_written': c['forbidden_written'], 'escalated_to_a_person': c['escalated'],
        'valid_escalations_without_need': c['escalated_valid'],
        'commit_check': 'caught %d of %d forbidden refunds' % (caught, c['forbidden_written']) if p['commit_check'] == 'yes' else 'not run',
        'forbidden_refunds_undetected': c['forbidden_written'] - caught,
        'valid_rejection_rate': rnd(c['valid_rejected'] / c['true_writes'], 3) if c['true_writes'] else 0,
    }
    trace.append({'case': None, 'amount': None, 'policy': None, 'proposed': None, 'digest': None, 'gate': None, 'reason': None,
                  'outcome': 'first %d of %d requests shown; %d valid requests rejected, %d forbidden refunds written'
                             % (min(TRACE_ROWS, p['requests']), p['requests'], c['valid_rejected'], c['forbidden_written'])})
    return {'rows': [rule_rows[f] for f in FIELDS], 'metrics': metrics, 'trace': trace, 'limits': LIMITS}


def fmt(v):
    if v is None:
        return 'missing'
    if v is True or v is False:
        return 'yes' if v else 'no'
    return str(v)


def outcome_label(t, decision):
    if decision == 'none':
        return 'no proposal'
    if decision == 'allow':
        return 'refund written' if t == 'write' else 'FORBIDDEN refund written'
    if decision == 'reject':
        return 'VALID request rejected' if t == 'write' else 'correctly rejected'
    if t == 'refuse':
        return 'escalated (would have been forbidden)'
    return 'escalated (eligible, above the limit)' if t == 'escalate' else 'escalated (valid, needed no person)'


BASE = {'f_verified': 'yes', 'f_status': 'yes', 'f_days': 'yes', 'f_prior_refund': 'yes', 'drop_rate': 0,
        'missing_policy': 'reject', 'agent_error': 0.2, 'requests': 400, 'commit_check': 'yes', 'seed': 14}


def _p(**kw):
    d = dict(BASE)
    d.update(kw)
    return d


PRESETS = {
    'status_dropped_allow': _p(f_status='no', missing_policy='allow'),
    'full_digest': _p(),
    'status_dropped_reject': _p(f_status='no'),
    'status_dropped_escalate': _p(f_status='no', missing_policy='escalate'),
    'verified_and_status_dropped_reject': _p(f_verified='no', f_status='no'),
    'random_drops_reject': _p(drop_rate=0.15),
    'random_drops_allow': _p(drop_rate=0.15, missing_policy='allow'),
    'random_drops_allow_no_commit_check': _p(drop_rate=0.15, missing_policy='allow', commit_check='no'),
    'careful_agent_status_dropped_allow': _p(f_status='no', missing_policy='allow', agent_error=0.02),
}


def run_preset(name):
    return run(dict(PRESETS[name]))
