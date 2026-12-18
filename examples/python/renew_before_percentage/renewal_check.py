"""cert-manager renewBeforePercentage: the 1.21 webhook check, the 1.22 webhook check and the renewal scheduler.

Author: Sandeep Belgavi. Companion to the aicassindra.com guide on cert-manager 1.22.0.

Ported from cert-manager source, with durations in integer nanoseconds as in Go's time.Duration:
  * v1.21.4 internal/apis/certmanager/validation/certificate.go: renewBefore = duration * (100 - pct) / 100
    (computed in float64), rejected when below 5 minutes or not below the duration.
  * v1.22.0 same file: pct must be in (0, 100); renewBefore = RenewBeforeFromPercentage(duration, pct), rejected
    when below 5 minutes unless allowLegacyRenewBeforePercentageOnUpdate keeps an unchanged spec updateable.
  * v1.22.0 pkg/util/pki/renewaltime.go: desiredRenewalTime and RenewBeforeFromPercentage, applied to the issued
    lifetime notAfter - notBefore, with renewBefore taking precedence and a default of one third of the lifetime.
Only the duration/percentage rules are modelled: no ARI, renewal windows, or the other Certificate validations.
"""
from __future__ import annotations

import argparse
import json

NS = 1
SECOND = 1_000_000_000
MINUTE = 60 * SECOND
HOUR = 60 * MINUTE
DAY = 24 * HOUR
MIN_RENEW_BEFORE = 5 * MINUTE
MIN_DURATION = HOUR
DEFAULT_DURATION = 90 * DAY


def go_div(a: int, b: int) -> int:
    """Go integer division truncates toward zero."""
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b > 0) else -q


def go_mod(a: int, b: int) -> int:
    return a - go_div(a, b) * b


def renew_before_from_percentage(duration: int, pct: int) -> int:
    # duration/100*pct + duration%100*pct/100 (v1.22.0 pkg/util/pki/renewaltime.go)
    return go_div(duration, 100) * pct + go_div(go_mod(duration, 100) * pct, 100)


def fmt(d: int) -> str:
    """A short Go-like duration string for whole seconds or more."""
    neg, d = d < 0, abs(d)
    s = d // SECOND
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    out = (f'{h}h' if h else '') + (f'{m}m' if h or m else '') + f'{sec}s'
    return ('-' if neg else '') + out


def validate_v121(duration: int, pct: int) -> list[str]:
    errs = []
    if duration < MIN_DURATION:
        errs.append('duration below 1h')
    rb = int(float(duration) * float(100 - pct) / 100)
    if rb < MIN_RENEW_BEFORE:
        errs.append('renewBeforePercentage must result in a renewBefore greater than 5m0s')
    if rb >= duration:
        errs.append('renewBeforePercentage must result in a renewBefore less than duration')
    return errs


def _legacy_ok(duration: int, pct: int) -> bool:
    if pct <= 0 or pct >= 100:
        return False
    old = duration - renew_before_from_percentage(duration, pct)
    return MIN_RENEW_BEFORE <= old < duration


def validate_v122(duration: int, pct: int, old: tuple[int, int] | None = None) -> list[str]:
    """old is the stored (duration, pct) for an update; None for a create."""
    errs = []
    if duration < MIN_DURATION:
        errs.append('duration below 1h')
    if pct <= 0 or pct >= 100:
        errs.append('must be an integer in the range (0,100)')
        return errs
    rb = renew_before_from_percentage(duration, pct)
    unchanged = old is not None and old == (duration, pct)
    if rb < MIN_RENEW_BEFORE and not (unchanged and _legacy_ok(duration, pct)):
        errs.append(f'renewBeforePercentage must result in a renewBefore of at least 5m0s; {pct}% of {fmt(duration)} is {fmt(rb)}')
    return errs


def desired_renew_before(issued_lifetime: int, renew_before: int | None, pct: int | None) -> int:
    if renew_before is not None and 0 < renew_before < issued_lifetime:
        return renew_before
    if pct is not None and 0 < pct < 100:
        return renew_before_from_percentage(issued_lifetime, pct)
    return go_div(issued_lifetime, 3)


def check(duration: int, pct: int, issued_lifetime: int | None = None, renew_before: int | None = None) -> dict:
    life = issued_lifetime if issued_lifetime is not None else duration
    rb = desired_renew_before(life, renew_before, pct)
    v121, v122 = validate_v121(duration, pct), validate_v122(duration, pct)
    return {
        'duration': fmt(duration), 'pct': pct, 'issued_lifetime': fmt(life),
        'v1_21_check_value': fmt(int(float(duration) * float(100 - pct) / 100)),
        'v1_22_check_value': fmt(renew_before_from_percentage(duration, pct)) if 0 < pct < 100 else None,
        'v1_21_create': 'accepted' if not v121 else 'rejected',
        'v1_22_create': 'accepted' if not v122 else 'rejected',
        'v1_22_unchanged_update': 'accepted' if not validate_v122(duration, pct, (duration, pct)) else 'rejected',
        'scheduler_renew_before': fmt(rb),
        'renews_at_fraction_of_lifetime': round(1 - rb / life, 4),
    }


CASES = [
    ('1h at 5%', HOUR, 5, None),
    ('1h at 95%', HOUR, 95, None),
    ('1h at 9%', HOUR, 9, None),
    ('90d at 10%', 90 * DAY, 10, None),
    ('24h at 25%, issuer caps at 8h', 24 * HOUR, 25, 8 * HOUR),
    ('2h at 4%', 2 * HOUR, 4, None),
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args()
    rows = [{'case': name, **check(d, p, life)} for name, d, p, life in CASES]
    if args.json:
        print(json.dumps(rows, indent=1))
        return
    for r in rows:
        print(f"{r['case']:<30} 1.21 checks {r['v1_21_check_value']:<9} -> {r['v1_21_create']:<8} "
              f"1.22 checks {str(r['v1_22_check_value']):<9} -> create {r['v1_22_create']:<8} unchanged update {r['v1_22_unchanged_update']:<8} "
              f"scheduler renews {r['scheduler_renew_before']} before expiry")


if __name__ == '__main__':
    main()
