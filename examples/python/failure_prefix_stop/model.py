"""Early termination of agent runs from failure patterns in their first K steps. Author: Sandeep Belgavi.

A small, readable reimplementation of the idea in Talavera and Eirinaki, arXiv 2611.04142 (3 November 2026):
mine closed ordered subsequences from K-step prefixes of labelled training traces, keep the ones that are
mostly failures, and stop a live run when the matched patterns' coverage passes a threshold.
Not the paper's code: patterns here are limited to length 1 to 3, mined by enumeration rather than BIDE+,
and coverage is defined below (the paper does not give its formula in the main text).
The interactive lab at aicassindra.com runs a JavaScript port of these exact rules.
"""
from __future__ import annotations

from itertools import combinations

VOCAB = ('CLICK', 'CLICK_VERIFY', 'TYPE', 'PARSE_FAIL', 'NAVIGATE', 'SCROLL', 'SUBMIT', 'STOP', 'SEARCH', 'READ')
MAX_PATTERN = 3


def _lines(text):
    for i, raw in enumerate(str(text or '').splitlines(), 1):
        s = raw.strip()
        if s and not s.startswith('#'):
            yield s, i


def parse_traces(text):
    out = []
    for line, n in _lines(text):
        if ':' not in line:
            raise ValueError(f'Line {n}: expected "train|test s|f: SYMBOL SYMBOL ..."')
        head, body = line.split(':', 1)
        hp = head.split()
        if len(hp) != 2 or hp[0] not in ('train', 'test') or hp[1] not in ('s', 'f'):
            raise ValueError(f'Line {n}: start with train or test, then s (success) or f (failure)')
        steps = body.split()
        if not steps:
            raise ValueError(f'Line {n}: a trace needs at least one step')
        if len(steps) > 30:
            raise ValueError(f'Line {n}: at most 30 steps (the step budget)')
        for s in steps:
            if s not in VOCAB:
                raise ValueError(f'Line {n}: unknown step {s}; use one of ' + ' '.join(VOCAB))
        out.append({'role': hp[0], 'fail': hp[1] == 'f', 'steps': steps, 'line': n})
    if len(out) > 400:
        raise ValueError('At most 400 traces')
    if not any(t['role'] == 'train' for t in out) or not any(t['role'] == 'test' for t in out):
        raise ValueError('Enter at least one train trace and one test trace')
    return out


def contains(seq, pat):
    """Ordered, not necessarily contiguous, subsequence match. Returns the matched positions (1-based) or None."""
    pos, j = [], 0
    for i, s in enumerate(seq):
        if j < len(pat) and s == pat[j]:
            pos.append(i + 1)
            j += 1
    return pos if j == len(pat) else None


def mine(train, k, min_support, min_precision):
    prefixes = [t['steps'][:k] for t in train]
    cands = set()
    for p in prefixes:
        for L in range(1, min(MAX_PATTERN, len(p)) + 1):
            for idx in combinations(range(len(p)), L):
                cands.add(tuple(p[i] for i in idx))
    need = min_support * len(train) / 100
    sets = {}
    for c in cands:
        hit = frozenset(i for i, p in enumerate(prefixes) if contains(p, c) is not None)
        if len(hit) >= need and hit:
            sets[c] = hit
    closed = [c for c, h in sets.items()
              if not any(len(d) > len(c) and sets[d] == h and contains(d, c) is not None for d in sets)]
    lib = []
    for c in closed:
        h = sets[c]
        fails = sum(1 for i in h if train[i]['fail'])
        prec = fails / len(h)
        if prec >= min_precision:
            lib.append({'pattern': ' > '.join(c), 'steps': list(c), 'support': len(h), 'precision': round(prec, 3)})
    lib.sort(key=lambda x: (-x['precision'], -x['support'], x['pattern']))
    return lib, len(closed), len(sets)


def step_tokens(t, per_step):
    """Input replay: step t re-sends the whole history, so its cost grows with t (tokens = per_step * t)."""
    return per_step * t


def run_tokens(n, per_step):
    return per_step * n * (n + 1) // 2


def earlystop(p):
    k, sup, prec, thr, per = p['k'], p['minSupport'], p['minPrecision'], p['threshold'], p['tokensPerStep']
    if not (isinstance(k, int) and 1 <= k <= 10):
        raise ValueError('K must be an integer from 1 to 10')
    if not (1 <= sup <= 100):
        raise ValueError('minimum support must be 1 to 100 percent')
    if not (0 <= prec <= 1):
        raise ValueError('minimum precision must be 0 to 1')
    if not (0 < thr <= 1):
        raise ValueError('threshold must be above 0 and at most 1')
    if not (isinstance(per, int) and 1 <= per <= 100000):
        raise ValueError('tokens per step must be an integer from 1 to 100000')
    traces = parse_traces(p['traces'])
    train = [t for t in traces if t['role'] == 'train']
    test = [t for t in traces if t['role'] == 'test']
    lib, n_closed, n_frequent = mine(train, k, sup, prec)
    trace = [f"Setup: K={k}, minimum support {sup}%, minimum failure precision {prec}, threshold {thr}, {per} tokens per step of history; "
             f"{len(train)} training traces ({sum(t['fail'] for t in train)} failures), {len(test)} test traces ({sum(t['fail'] for t in test)} failures)."]
    trace.append(f"Mining: {n_frequent} frequent patterns in the {k}-step prefixes, {n_closed} closed, {len(lib)} kept with failure precision at least {prec}.")
    for e in lib[:8]:
        trace.append(f"Library: [{e['pattern']}] in {e['support']} training prefixes, failure precision {e['precision']}.")
    if len(lib) > 8:
        trace.append(f"Library: {len(lib) - 8} more patterns not listed here (all are in the export).")
    rows = []
    m = {'libraryPatterns': len(lib), 'terminated': 0, 'truePositives': 0, 'falsePositives': 0, 'precision': '-', 'recall': '-',
         'successKillRate': '-', 'tokenSavingsPct': 0.0}
    total_tokens = sum(run_tokens(len(t['steps']), per) for t in test)
    saved = 0
    n_fail = sum(t['fail'] for t in test)
    n_succ = len(test) - n_fail
    for idx, t in enumerate(test, 1):
        n = len(t['steps'])
        if n <= k:
            cov, matched, stop = 0.0, [], False
            note = f'run ended at step {n}, before the check at step {k}'
        else:
            pref = t['steps'][:k]
            matched = [e for e in lib if contains(pref, e['steps']) is not None]
            cov = round(sum(e['precision'] for e in matched) / len(lib), 3) if lib else 0.0
            stop = cov >= thr
            note = f'coverage {cov} {">=" if stop else "<"} {thr}'
        s = run_tokens(n, per) - run_tokens(k, per) if stop else 0
        saved += s
        if stop:
            m['terminated'] += 1
            m['truePositives' if t['fail'] else 'falsePositives'] += 1
        rows.append({'n': idx, 'label': 'failure' if t['fail'] else 'success', 'steps': n, 'matched': len(matched), 'coverage': cov,
                     'decision': ('stop at step ' + str(k)) if stop else 'continue', 'tokensSaved': s})
        why = ', '.join('[' + e['pattern'] + ']' for e in matched[:3]) + (' and more' if len(matched) > 3 else '')
        trace.append(f"Test {idx} ({'failure' if t['fail'] else 'success'}, {n} steps): {len(matched)} patterns matched{(' ' + why) if matched else ''}; {note}. "
                     f"{'Stopped: ' + str(s) + ' tokens not spent' + ('; this run would have succeeded' if not t['fail'] else '') if stop else 'Continues.'}")
    if m['terminated']:
        m['precision'] = round(m['truePositives'] / m['terminated'], 3)
    if n_fail:
        m['recall'] = round(m['truePositives'] / n_fail, 3)
    if n_succ:
        m['successKillRate'] = round(m['falsePositives'] / n_succ, 3)
    m['tokenSavingsPct'] = round(100 * saved / total_tokens, 1) if total_tokens else 0.0
    if not lib:
        verdict = 'no failure patterns: nothing can be stopped'
    elif n_succ and m['falsePositives'] / n_succ > 0.05:
        verdict = 'kills too many successful runs'
    elif m['terminated'] == 0:
        verdict = 'safe but saves nothing'
    else:
        verdict = 'usable operating point'
    m['verdict'] = verdict
    trace.append(f"Summary: stopped {m['terminated']} of {len(test)} test runs ({m['truePositives']} failures, {m['falsePositives']} successes), "
                 f"precision {m['precision']}, recall {m['recall']}, success kill rate {m['successKillRate']}, {m['tokenSavingsPct']}% of test tokens saved. Verdict: {verdict}.")
    return {'rows': rows, 'metrics': m, 'trace': trace, 'library': lib}


def _presets():
    import json
    from pathlib import Path
    f = json.loads(Path(__file__).with_name('fixtures.json').read_text(encoding='utf-8'))
    both, shift = f['train'] + '\n' + f['test'], f['train'] + '\n' + f['shift_test']

    def mk(k, thr, extra=None, events=None):
        fields = {'k': k, 'minSupport': 5, 'minPrecision': 0.5, 'threshold': thr, 'tokensPerStep': 900}
        fields.update(extra or {})
        return {'fields': fields, 'events': events or both}
    return {'recommended': mk(5, 0.15), 'loose': mk(5, 0.1), 'short_prefix': mk(3, 0.15), 'long_prefix': mk(8, 0.15),
            'strict': mk(5, 0.3), 'high_precision': mk(5, 0.15, {'minPrecision': 0.8}), 'shifted_agent': mk(5, 0.15, None, shift)}


PRESETS = _presets()


def preset(name):
    pr = PRESETS[name]
    return earlystop(dict(pr['fields'], traces=pr['events']))
