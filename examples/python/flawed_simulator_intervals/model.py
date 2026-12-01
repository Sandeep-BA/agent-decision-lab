"""Where to measure when the simulator is wrong: an original teaching model. Author: Sandeep Belgavi.

Each synthetic task has a material property k0 (the value at room temperature, which the task asks for). The true
property rises with temperature: at heating level h (fraction of full power) an experiment effectively measures
k0 * (1 + drift * h). The supplied simulator assumes a constant property, so each experiment's fitted value is biased
upward by the drift, and the fit gets worse (misfit) as drift * h grows. Gentle experiments are unbiased but noisy
(noise on the natural-log scale with sd noise / h); hard experiments are precise but biased. An estimation strategy turns the experiments into
a 95 percent interval for log10(k0). Scoring uses the proper interval score of Gneiting and Raftery on the log10 scale,
as SciResearch-Eval does: width + 40 * miss below + 40 * miss above.

This is a toy with invented physics, not SciResearch-Eval's heat-conduction environment.
"""
import math

VERSION = '2026-11-18.1'
STRATEGIES = ('pool_all', 'strongest_signal', 'gentle_only', 'misfit_filter', 'extrapolate_zero')
DESIGNS = {'hard_only': (0.8, 0.9, 1.0), 'mixed': (0.2, 0.5, 1.0), 'gentle_and_hard': (0.1, 0.2, 0.9, 1.0),
           'gentle_only_design': (0.1, 0.15, 0.2)}
Z = 1.959964
TRACE_TASKS = 12
LIMITS = ('Invented one-parameter physics: the property drifts linearly with heating and the simulator ignores it. '
          'Noise is uniform-sum, not a fitted error model. Misfit is a stand-in for a residual check. Real benchmarks '
          'have several properties, solver artefacts and agent-chosen designs.')
BASE = {'estimate_from': 'pool_all', 'design': 'mixed', 'repeats': 2, 'noise_pct': 2, 'drift_pct': 40,
        'wrong_share_pct': 100, 'widen_pct': 100, 'misfit_limit': 2, 'tasks': 60, 'seed': 18}
PRESETS = {
    'pool_all_mixed': {},
    'pool_all_widened': {'widen_pct': 300},
    'strongest_signal': {'estimate_from': 'strongest_signal'},
    'hard_only_design': {'design': 'hard_only'},
    'gentle_only': {'estimate_from': 'gentle_only'},
    'gentle_design_more_repeats': {'estimate_from': 'gentle_only', 'design': 'gentle_only_design', 'repeats': 5},
    'misfit_filter': {'estimate_from': 'misfit_filter', 'design': 'gentle_and_hard'},
    'extrapolate_zero': {'estimate_from': 'extrapolate_zero', 'design': 'gentle_and_hard'},
    'simulator_right': {'wrong_share_pct': 0},
}


def rng(seed):
    """mulberry32, identical to the browser lab."""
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


def add(xs):
    """Plain left-to-right float sum. Python 3.12+ sum() compensates rounding, the browser does not."""
    total = 0.0
    for x in xs:
        total += x
    return total


def interval_score(lo, hi, y, alpha=0.05):
    return (hi - lo) + (2 / alpha) * max(lo - y, 0) + (2 / alpha) * max(y - hi, 0)


def r6(x):
    return math.floor(x * 1e6 + 0.5) / 1e6


def _int(p, k, lo, hi):
    v = p[k]
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != int(v):
        raise ValueError(k + ' must be a whole number')
    if not lo <= v <= hi:
        raise ValueError(f'{k} must be between {lo} and {hi}')


def validate(p):
    if p['estimate_from'] not in STRATEGIES:
        raise ValueError('estimate_from must be one of ' + ', '.join(STRATEGIES))
    if p['design'] not in DESIGNS:
        raise ValueError('design must be one of ' + ', '.join(DESIGNS))
    _int(p, 'repeats', 1, 5)
    _int(p, 'noise_pct', 1, 20)
    _int(p, 'drift_pct', 0, 200)
    _int(p, 'wrong_share_pct', 0, 100)
    _int(p, 'widen_pct', 100, 1000)
    _int(p, 'misfit_limit', 1, 20)
    _int(p, 'tasks', 10, 200)
    _int(p, 'seed', 0, 1000000)


def weighted(points):
    """Inverse-variance weighted mean of (log10 value, sd) pairs and its standard error."""
    w = [1 / (sd * sd) for _, sd in points]
    s = add(w)
    return add(wi * v for wi, (v, _) in zip(w, points)) / s, math.sqrt(1 / s)


def extrapolate(points):
    """Weighted least squares of log10 value on heating level; intercept and its standard error at h = 0."""
    hs = sorted({h for h, _, _ in points})
    if len(hs) < 2:
        return None
    w = [1 / (sd * sd) for _, _, sd in points]
    sw = add(w)
    mx = add(wi * h for wi, (h, _, _) in zip(w, points)) / sw
    my = add(wi * v for wi, (_, v, _) in zip(w, points)) / sw
    sxx = add(wi * (h - mx) * (h - mx) for wi, (h, _, _) in zip(w, points))
    b1 = add(wi * (h - mx) * (v - my) for wi, (h, v, _) in zip(w, points)) / sxx
    b0 = my - b1 * mx
    se = math.sqrt(1 / sw + mx * mx / sxx)
    return b0, se


def run(p):
    validate(p)
    r = rng(p['seed'])
    levels = [h for h in DESIGNS[p['design']] for _ in range(p['repeats'])]
    noise = p['noise_pct'] / 100
    rows, trace = [], []
    covered, scores, widths, errs, used_misfit = 0, [], [], [], 0
    for t in range(p['tasks']):
        k0 = 0.4 + 1.2 * r()
        wrong = r() * 100 < p['wrong_share_pct']
        drift = (p['drift_pct'] / 100) * (0.5 + r()) if wrong else 0.0
        exps = []
        for h in levels:
            eps = (r() + r() + r() - 1.5) * 2 * (noise / h)          # sd of the uniform sum = noise / h
            sd_log = (noise / h) / math.log(10)
            q = drift * h * h / (2 * noise)
            misfit = math.sqrt(1 + q * q)
            exps.append((h, math.log10(k0 * (1 + drift * h)) + eps / math.log(10), sd_log, misfit))
        how = p['estimate_from']
        if how == 'pool_all':
            chosen = exps
        elif how == 'strongest_signal':
            top = max(h for h, *_ in exps)
            chosen = [e for e in exps if e[0] == top]
        elif how == 'gentle_only':
            low = [e for e in exps if e[0] <= 0.3]
            chosen = low or [e for e in exps if e[0] == min(x[0] for x in exps)]
        elif how == 'misfit_filter':
            ok = [e for e in exps if e[3] <= p['misfit_limit']]
            chosen = ok or [min(exps, key=lambda e: e[3])]
        else:
            chosen = exps
        fit = extrapolate([(h, v, sd) for h, v, sd, _ in chosen]) if how == 'extrapolate_zero' else None
        if fit is None:
            centre, se = weighted([(v, sd) for _, v, sd, _ in chosen])
            method = how if how != 'extrapolate_zero' else 'extrapolate_zero fell back to a weighted mean (one level)'
        else:
            centre, se = fit
            method = how
        half = Z * se * p['widen_pct'] / 100
        lo, hi, y = centre - half, centre + half, math.log10(k0)
        score = interval_score(lo, hi, y)
        hit = lo <= y <= hi
        covered += hit
        scores.append(score)
        widths.append(hi - lo)
        errs.append(abs(10 ** centre / k0 - 1))
        if any(e[3] > 2 for e in chosen):
            used_misfit += 1
        rows.append({'task': t + 1, 'k0': r6(k0), 'drift_at_full_power': r6(drift), 'experiments_used': len(chosen),
                     'estimate': r6(10 ** centre), 'low': r6(10 ** lo), 'high': r6(10 ** hi), 'covered': hit, 'score': r6(score)})
        if len(trace) < TRACE_TASKS:
            trace.append(f"task {t + 1}: true k0 {k0:.3f}, drift {drift:.3f} at full power; {len(chosen)} of {len(exps)} "
                         f"experiments used ({method}); worst misfit used {max(e[3] for e in chosen):.2f}x noise; "
                         f"reported {10 ** centre:.3f} [{10 ** lo:.3f}, {10 ** hi:.3f}]; "
                         f"{'contains' if hit else 'misses'} the truth; interval score {score:.3f}")
    n = p['tasks']
    m = {'estimate_from': how, 'design': p['design'], 'coverage_pct': r6(100 * covered / n),
         'missed_tasks': n - covered,
         'geometric_mean_interval_score': r6(math.exp(add(math.log(s) for s in scores) / n)),
         'mean_width_log10': r6(add(widths) / n),
         'median_abs_error_pct': r6(100 * sorted(errs)[n // 2]),
         'tasks_using_misfit_above_2x': used_misfit,
         'experiments_per_task': len(levels)}
    return {'model_version': VERSION, 'metrics': m, 'rows': rows, 'trace': trace, 'limits': LIMITS}


def run_preset(name):
    p = dict(BASE)
    p.update(PRESETS[name])
    return run(p)
