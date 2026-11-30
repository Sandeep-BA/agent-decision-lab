"""Validate an LLM judge against reviewer labels before it replaces review. Author: Sandeep Belgavi.

Labels are 'fail' (the response breaks policy) or 'pass'. Everything is computed from counts with the
standard library: the confusion matrix, raw agreement, Cohen's kappa, recall and precision on the
failure class with Wilson score intervals, and the calibration-set size needed to bound recall.
"""
import math

Z95 = 1.959963984540054


def confusion(pairs):
    """pairs: iterable of (reviewer, judge) labels. Returns counts with 'fail' as the positive class."""
    c = {'tp': 0, 'fn': 0, 'fp': 0, 'tn': 0}
    for reviewer, judge in pairs:
        if reviewer == 'fail':
            c['tp' if judge == 'fail' else 'fn'] += 1
        else:
            c['fp' if judge == 'fail' else 'tn'] += 1
    return c


def wilson(k, n, z=Z95):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, mid - half), min(1.0, mid + half))


def report(c):
    n = sum(c.values())
    agree = (c['tp'] + c['tn']) / n
    # Expected agreement by chance, from each rater's own label rates.
    r_fail, j_fail = (c['tp'] + c['fn']) / n, (c['tp'] + c['fp']) / n
    expected = r_fail * j_fail + (1 - r_fail) * (1 - j_fail)
    kappa = (agree - expected) / (1 - expected) if expected < 1 else 0.0
    fails, flagged = c['tp'] + c['fn'], c['tp'] + c['fp']
    recall = c['tp'] / fails if fails else None
    precision = c['tp'] / flagged if flagged else None
    r_lo, r_hi = wilson(c['tp'], fails)
    return {'cases': n, **c, 'failure_prevalence': round(r_fail, 4), 'agreement': round(agree, 4), 'chance_agreement': round(expected, 4),
            'kappa': round(kappa, 3), 'fail_recall': None if recall is None else round(recall, 3),
            'fail_recall_95ci': [round(r_lo, 3), round(r_hi, 3)],
            'fail_precision': None if precision is None else round(precision, 3)}


def failures_needed(expected_recall, half_width, z=Z95):
    """Failures to label so a normal-approximation 95% interval on recall is about +/- half_width."""
    return math.ceil(z * z * expected_recall * (1 - expected_recall) / (half_width * half_width))


def cases_needed(failures, prevalence):
    """Random sample size that yields that many failures on average at the given prevalence."""
    return math.ceil(failures / prevalence)


def pairs_from_counts(tp, fn, fp, tn):
    return [('fail', 'fail')] * tp + [('fail', 'pass')] * fn + [('pass', 'fail')] * fp + [('pass', 'pass')] * tn


def decide(r, min_recall_lower=0.8, min_kappa=0.6):
    """A judge may replace review of the failure class only if the lower end of its recall interval clears the bar."""
    ok = r['fail_recall'] is not None and r['fail_recall_95ci'][0] >= min_recall_lower and r['kappa'] >= min_kappa
    why = []
    if r['fail_recall_95ci'][0] < min_recall_lower:
        why.append(f"recall lower bound {r['fail_recall_95ci'][0]} is below {min_recall_lower}")
    if r['kappa'] < min_kappa:
        why.append(f"kappa {r['kappa']} is below {min_kappa}")
    return {'replace_review': ok, 'why': why or ['recall lower bound and kappa clear the bar']}
