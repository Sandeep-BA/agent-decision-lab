"""Reasoning tokens inside the output budget: size the cap from measurements, handle incomplete responses.
Author: Sandeep Belgavi.

Offline and synthetic. No provider is called. Token counts are seeded draws standing in for the usage numbers a
reasoning model reports (output_tokens and output_tokens_details.reasoning_tokens in the OpenAI Responses API).
Assumption, stated because it matters: a request's reasoning length does not depend on the cap. Real models may
reason differently under different settings; measure your own.
"""
import math
import random

CLASSES = {
    # name: (median reasoning tokens, spread factor, answer tokens)
    'order_lookup': (300, 1.6, 120),
    'return_policy_question': (1800, 1.8, 260),
    'refund_reconciliation': (7000, 2.0, 600),
}


def draw(rng, cls):
    median, spread, answer = CLASSES[cls]
    z = (rng.random() + rng.random() + rng.random() - 1.5) * 2      # roughly standard normal, bounded
    return {'class': cls, 'reasoning': int(median * spread ** z), 'answer': answer}


def sample(n_per_class, seed):
    rng = random.Random(seed)
    return [draw(rng, c) for c in CLASSES for _ in range(n_per_class)]


def percentile(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, math.ceil(q * len(xs)) - 1)]


def respond(req, cap):
    """What a response looks like for one request under a max_output_tokens cap."""
    need = req['reasoning'] + req['answer']
    if need <= cap:
        return {'status': 'completed', 'visible_tokens': req['answer'], 'billed_output': need}
    visible = max(0, cap - req['reasoning'])
    return {'status': 'incomplete', 'incomplete_details': {'reason': 'max_output_tokens'},
            'visible_tokens': visible, 'billed_output': cap}


def classify(resp):
    """Treat incomplete as its own outcome. Never hand partial or empty text to the next step as an answer."""
    if resp['status'] == 'completed':
        return 'answer'
    if resp.get('incomplete_details', {}).get('reason') == 'max_output_tokens':
        return 'cut_before_answer' if resp['visible_tokens'] == 0 else 'cut_mid_answer'
    return 'other_incomplete'


def caps_from_calibration(calib, q=0.95, margin=1.2):
    """One cap per class: the q-quantile of measured reasoning plus the largest answer, times a margin."""
    caps = {}
    for c in CLASSES:
        rs = [r['reasoning'] for r in calib if r['class'] == c]
        ans = max(r['answer'] for r in calib if r['class'] == c)
        caps[c] = int(math.ceil((percentile(rs, q) + ans) * margin / 100.0)) * 100
    return caps


def evaluate(requests, cap_for, retry_ceiling=None):
    """cap_for(class) -> cap. With retry_ceiling, an incomplete response is retried once with the cap doubled
    (but not above the ceiling); both attempts are billed."""
    out = {'requests': len(requests), 'answers': 0, 'cut_before_answer': 0, 'cut_mid_answer': 0, 'retried': 0,
           'answers_after_retry': 0, 'billed_output_tokens': 0, 'billed_on_incomplete': 0, 'by_class': {}}
    for req in requests:
        cap = cap_for(req['class'])
        resp = respond(req, cap)
        kind = classify(resp)
        out['billed_output_tokens'] += resp['billed_output']
        bc = out['by_class'].setdefault(req['class'], {'answers': 0, 'incomplete': 0})
        if kind == 'answer':
            out['answers'] += 1
            bc['answers'] += 1
            continue
        out[kind] += 1
        bc['incomplete'] += 1
        out['billed_on_incomplete'] += resp['billed_output']
        if retry_ceiling:
            out['retried'] += 1
            second = respond(req, min(cap * 2, retry_ceiling))
            out['billed_output_tokens'] += second['billed_output']
            if classify(second) == 'answer':
                out['answers_after_retry'] += 1
            else:
                out['billed_on_incomplete'] += second['billed_output']
    out['incomplete_share_pct'] = round(100 * (out['cut_before_answer'] + out['cut_mid_answer']) / out['requests'], 1)
    out['wasted_share_pct'] = round(100 * out['billed_on_incomplete'] / out['billed_output_tokens'], 1)
    return out


def report(seed_calibration=11, seed_eval=18, n=200):
    calib, live = sample(n, seed_calibration), sample(n, seed_eval)
    caps = caps_from_calibration(calib)
    measured = {c: {'p50': percentile([r['reasoning'] for r in calib if r['class'] == c], 0.5),
                    'p95': percentile([r['reasoning'] for r in calib if r['class'] == c], 0.95),
                    'max': max(r['reasoning'] for r in calib if r['class'] == c)} for c in CLASSES}
    return {
        'calibration_reasoning_tokens': measured,
        'caps_from_calibration': caps,
        'fixed_2000': evaluate(live, lambda c: 2000),
        'fixed_2000_retry_once': evaluate(live, lambda c: 2000, retry_ceiling=32000),
        'fixed_25000': evaluate(live, lambda c: 25000),
        'per_class_p95': evaluate(live, lambda c: caps[c]),
        'per_class_p95_retry_once': evaluate(live, lambda c: caps[c], retry_ceiling=32000),
    }
