"""A deterministic refund calculator and a numeric grounding check for an agent's reply.

Author: Sandeep Belgavi. Companion to the aicassindra.com guide on keeping refund arithmetic out of the model.

The calculator works in integer cents and basis points, so every figure is exact and identical in Python and in
the JavaScript port used by the companion interactive lab. A "float" mode repeats the same steps in binary
floating point to show where that drifts. The grounding check extracts every money amount from a drafted reply
and requires each one to equal a figure the calculator published for this case; anything else blocks the reply.

Order data is synthetic (Belgavi's Book Store, help-desk case CASE-4107). No model is called.
"""
from __future__ import annotations

import argparse
import json
import math
import re

ORDER = {
    'case': 'CASE-4107',
    'lines': [  # (sku, unit price in cents, quantity ordered)
        ('BK-ATLAS', 1299, 1),
        ('BK-POEMS', 1335, 3),
        ('BK-NOTES', 895, 2),
    ],
    'coupon_bp': 1500,   # 15.00 percent off the whole order, prorated by line value
    'tax_bp': 825,       # 8.25 percent tax on the discounted amount
}
RETURNS = {'BK-POEMS': 1, 'BK-NOTES': 1}


def div_round(num: int, den: int, mode: str) -> int:
    """Round num/den to an integer: half_up (away from zero on ties) or half_even. Exact integer arithmetic."""
    if den <= 0:
        raise ValueError('den must be positive')
    q, r = divmod(abs(num), den)
    twice = 2 * r
    if twice > den or (twice == den and (mode == 'half_up' or q % 2 == 1)):
        q += 1
    return q if num >= 0 else -q


def calculate(order: dict, returns: dict, rounding: str = 'half_up', where: str = 'per_line', arithmetic: str = 'exact') -> dict:
    if rounding not in ('half_up', 'half_even') or where not in ('per_line', 'on_total') or arithmetic not in ('exact', 'float'):
        raise ValueError('bad policy')
    lines = {sku: (price, qty) for sku, price, qty in order['lines']}
    for sku, n in returns.items():
        if sku not in lines or not (0 <= n <= lines[sku][1]):
            raise ValueError(f'cannot return {n} of {sku}')
    c, t = order['coupon_bp'], order['tax_bp']
    if arithmetic == 'float':
        # The same steps in binary floating point, rounded half up to cents at the end.
        items = sum(lines[s][0] / 100 * n * (1 - c / 10000) for s, n in returns.items())
        tax = items * t / 10000
        items_c, tax_c = math.floor(items * 100 + 0.5), math.floor(tax * 100 + 0.5)
        return {'refund.items': items_c, 'refund.tax': tax_c, 'refund.total': items_c + tax_c}
    if where == 'per_line':
        items_c = tax_c = 0
        for s, n in returns.items():
            # gross * (10000 - c) / 10000, rounded once per line; tax on the rounded line amount, rounded once per line
            net = div_round(lines[s][0] * n * (10000 - c), 10000, rounding)
            items_c += net
            tax_c += div_round(net * t, 10000, rounding)
    else:
        gross = sum(lines[s][0] * n for s, n in returns.items())
        items_c = div_round(gross * (10000 - c), 10000, rounding)
        tax_c = div_round(gross * (10000 - c) * t, 10000 * 10000, rounding)
    return {'refund.items': items_c, 'refund.tax': tax_c, 'refund.total': items_c + tax_c}


MONEY = re.compile(r'\$\s?(\d{1,6}(?:,\d{3})*\.\d{2})')


def cents(s: str) -> int:
    whole, frac = s.replace(',', '').split('.')
    return int(whole) * 100 + int(frac)


def money(c: int) -> str:
    return f'${c // 100}.{c % 100:02d}'


def grounding_check(reply: str, figures: dict) -> dict:
    allowed = {v: k for k, v in figures.items()}
    found = [cents(m) for m in MONEY.findall(reply)]
    unknown = [money(v) for v in found if v not in allowed]
    matched = [allowed[v] for v in found if v in allowed]
    # Every amount must be a published figure, and a refund reply must state the total.
    verdict = 'block_unknown_amount' if unknown else ('send' if 'refund.total' in matched else 'block_missing_total')
    return {'amounts': [money(v) for v in found], 'matched': matched, 'unknown': unknown, 'verdict': verdict}


def drafts(f: dict) -> dict:
    return {
        'grounded': f"Your refund for {ORDER['case']} is {money(f['refund.total'])}: {money(f['refund.items'])} for the books and {money(f['refund.tax'])} tax.",
        'model_math': f"Your refund for {ORDER['case']} is {money(f['refund.total'] + 1)} including tax.",
        'forgot_coupon': f"We will refund {money(1335 + 895)} for the returned books plus tax.",
        'no_amount': 'Your refund has been approved and will reach your card in five working days.',
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args()
    out = {}
    for policy in (('half_up', 'per_line', 'exact'), ('half_even', 'per_line', 'exact'), ('half_up', 'on_total', 'exact'), ('half_up', 'per_line', 'float')):
        out['/'.join(policy)] = {k: money(v) for k, v in calculate(ORDER, RETURNS, *policy).items()}
    figs = calculate(ORDER, RETURNS)
    checks = {k: grounding_check(v, figs)['verdict'] + ' ' + ','.join(grounding_check(v, figs)['unknown']) for k, v in drafts(figs).items()}
    if args.json:
        print(json.dumps({'policies': out, 'checks': checks}, indent=1))
        return
    for k, v in out.items():
        print(f"{k:<26} items={v['refund.items']:<7} tax={v['refund.tax']:<6} total={v['refund.total']}")
    for k, v in checks.items():
        print(f'draft {k:<14} -> {v.strip()}')


if __name__ == '__main__':
    main()
