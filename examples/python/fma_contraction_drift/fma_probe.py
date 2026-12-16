"""Show what floating-point contraction does to exact expectations, on the CPU.
Author: Sandeep Belgavi.

A compiler allowed to contract a*b + c into fma(a, b, c) rounds once instead of twice.
clang's HIP default (-ffp-contract=fast) may also fuse across statements. This script
uses Python 3.13's math.fma, which rounds once like the hardware instruction, to show the
same arithmetic both ways. It does not run GPU code or any compiler.

Usage: python fma_probe.py [--json out.json]
"""
import json, math, random, sys

from tolerances import close, safe_hypot_diff

if not hasattr(math, 'fma'):
    sys.exit('Python 3.13 or newer is required for math.fma')


def diff_of_products(a, b, c, d, contract):
    """a*b - c*d, either rounded at each step or with the first product fused."""
    if contract:
        return math.fma(a, b, -(c * d))
    return a * b - c * d


def cases():
    out = {}
    a = 1 / 3
    out['same_product'] = {'a': a, 'b': 3.0, 'separate': diff_of_products(a, 3.0, a, 3.0, False),
                           'contracted': diff_of_products(a, 3.0, a, 3.0, True)}
    # sqrt(x*x - y*y) with x == y: separate rounding gives 0; contraction gives the rounding
    # error of x*x, which is negative for about half of all x, and sqrt of a negative is NaN.
    rng = random.Random(1212)
    nan_count, total, first = 0, 10000, None
    for _ in range(total):
        x = rng.uniform(1, 2)
        r = diff_of_products(x, x, x, x, True)
        if r < 0:
            nan_count += 1
            if first is None:
                first = {'x': x, 'contracted': r, 'sqrt': 'nan'}
    out['sqrt_of_equal_squares'] = {'samples': total, 'negative_after_contraction': nan_count, 'example': first}
    # Dot products of 64 elements: how often does a fused accumulation differ in the last bits?
    rng = random.Random(64)
    differ, trials, max_rel, accepted = 0, 2000, 0.0, 0
    for _ in range(trials):
        xs = [rng.uniform(-1, 1) for _ in range(64)]
        ys = [rng.uniform(-1, 1) for _ in range(64)]
        s1 = s2 = 0.0
        for x, y in zip(xs, ys):
            s1 = s1 + x * y
            s2 = math.fma(x, y, s2)
        scale = sum(abs(x * y) for x, y in zip(xs, ys))
        accepted += close(s1, s2, 64, scale)
        if s1 != s2:
            differ += 1
            max_rel = max(max_rel, abs(s1 - s2) / max(abs(s1), 1e-300))
    out['dot64'] = {'trials': trials, 'bitwise_different': differ, 'max_relative_difference': max_rel,
                    'all_within_1e-12_relative': max_rel < 1e-12, 'accepted_by_derived_tolerance': accepted}
    # the rewritten form never goes negative for equal inputs
    rng = random.Random(1212)
    xs = [rng.uniform(1, 2) for _ in range(10000)]
    out['safe_hypot_diff_equal_inputs'] = {'samples': len(xs), 'nan': sum(math.isnan(safe_hypot_diff(x, x)) for x in xs),
                                           'nonzero': sum(safe_hypot_diff(x, x) != 0.0 for x in xs)}
    return out


if __name__ == '__main__':
    r = cases()
    print(f"a*b - a*b, a=1/3, b=3:  separate {r['same_product']['separate']!r}  contracted {r['same_product']['contracted']!r}")
    s = r['sqrt_of_equal_squares']
    print(f"sqrt(x*x - x*x): {s['negative_after_contraction']} of {s['samples']} contracted results are negative (NaN after sqrt); e.g. x={s['example']['x']!r} gives {s['example']['contracted']!r}")
    d = r['dot64']
    print(f"64-element dot products: {d['bitwise_different']} of {d['trials']} differ bitwise; max relative difference {d['max_relative_difference']:.3e}")
    print(f"derived tolerance close(plain, fused, 64, scale) accepts {d['accepted_by_derived_tolerance']} of {d['trials']}")
    h = r['safe_hypot_diff_equal_inputs']
    print(f"safe_hypot_diff(x, x): {h['nan']} NaN and {h['nonzero']} nonzero results of {h['samples']}")
    if '--json' in sys.argv:
        with open(sys.argv[sys.argv.index('--json') + 1], 'w', encoding='utf-8') as f:
            json.dump(r, f, indent=1)
