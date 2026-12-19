"""Exact rounding of float64 to short formats, once and through float32. Author: Sandeep Belgavi.

Standard library only. Every step works on exact fractions, so the result does not depend on hardware casts.
"""
import argparse
import math
import random
from fractions import Fraction

# name: (significand bits including the hidden bit, smallest normal exponent, largest exponent)
FORMATS = {'float32': (24, -126, 127), 'float16': (11, -14, 15), 'bfloat16': (8, -126, 127)}


def round_to(value, fmt, mode='nearest_even'):
    """Round one finite number to a format. mode is nearest_even or odd."""
    p, emin, emax = FORMATS[fmt]
    x = Fraction(value)
    if x == 0:
        return x
    sign, x = (-1, -x) if x < 0 else (1, x)
    e = x.numerator.bit_length() - x.denominator.bit_length()
    if Fraction(2) ** e > x:
        e -= 1
    unit = Fraction(2) ** (max(e, emin) - p + 1)
    q, r = divmod(x, unit)
    if mode == 'odd':
        q |= 1 if r else 0
    elif 2 * r > unit or (2 * r == unit and q % 2):
        q += 1
    y = q * unit
    if y >= Fraction(2) ** (emax + 1):
        if mode == 'odd':
            return sign * (Fraction(2) ** (emax + 1) - Fraction(2) ** (emax - p + 1))
        return math.copysign(math.inf, sign)
    return sign * y


def direct(value, fmt):
    return round_to(value, fmt)


def twice(value, fmt):
    """float64 to float32 to the target, both to nearest: the old default path."""
    first = round_to(value, 'float32')
    return first if first in (math.inf, -math.inf) else round_to(first, fmt)


def via_odd(value, fmt):
    """float64 to float32 rounding to odd, then to nearest: one correct rounding in effect."""
    return round_to(round_to(value, 'float32', 'odd'), fmt)


def mismatches(fmt, n, seed):
    """Count uniform samples from [1, 2) where the two paths differ, and check the odd path."""
    rng = random.Random(seed)
    bad = 0
    for _ in range(n):
        x = 1 + rng.getrandbits(52) / 2 ** 52
        d = direct(x, fmt)
        bad += twice(x, fmt) != d
        assert via_odd(x, fmt) == d
    return bad


CASES = [('just above a float16 midpoint', 1 + 2 ** -11 + 2 ** -40, 'float16'),
         ('just below the next midpoint', 1 + 3 * 2 ** -11 - 2 ** -40, 'float16'),
         ('exactly on the midpoint', 1 + 2 ** -11, 'float16'),
         ('just above a bfloat16 midpoint', 1 + 2 ** -8 + 2 ** -40, 'bfloat16'),
         ('integer 2**24 + 2**16 + 1', float(2 ** 24 + 2 ** 16 + 1), 'bfloat16'),
         ('just below the float16 overflow edge', 65520 - 2 ** -20, 'float16'),
         ('0.1', 0.1, 'float16')]


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--samples', type=int, default=400_000)
    a.add_argument('--seed', type=int, default=19)
    args = a.parse_args()
    print(f"{'input':38}{'target':10}{'once':>20}{'through float32':>20}{'round to odd':>20}")
    for name, x, fmt in CASES:
        print(f'{name:38}{fmt:10}' + ''.join(f'{float(f(x, fmt))!r:>20}' for f in (direct, twice, via_odd)))
    for fmt in ('float16', 'bfloat16'):
        p = FORMATS[fmt][0]
        print(f'{fmt}: {mismatches(fmt, args.samples, args.seed)} of {args.samples} uniform samples differ; '
              f'estimate 2**-{25 - p} gives {args.samples / 2 ** (25 - p):.1f}')


if __name__ == '__main__':
    main()
