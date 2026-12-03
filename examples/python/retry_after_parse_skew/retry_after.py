"""Parse an HTTP Retry-After value (RFC 9110 section 10.2.3) into a bounded wait. Author: Sandeep Belgavi.

Original teaching example, standard library only.
- delay-seconds: one or more ASCII digits (optional surrounding whitespace is tolerated).
- HTTP-date: IMF-fixdate, plus the obsolete RFC 850 and asctime forms that recipients must accept.
The date form is converted against the response's own Date header when present, so a client whose
clock is wrong still waits the interval the server meant. Without a Date header it falls back to the
local clock. Invalid values return None so the caller uses its own backoff instead.
"""
import re
from datetime import datetime, timezone

_DIGITS = re.compile(r'^\s*([0-9]+)\s*$')
_FORMATS = ('%a, %d %b %Y %H:%M:%S GMT',    # IMF-fixdate: Sun, 06 Nov 1994 08:49:37 GMT
            '%A, %d-%b-%y %H:%M:%S GMT',    # RFC 850:     Sunday, 06-Nov-94 08:49:37 GMT
            '%a %b %d %H:%M:%S %Y')         # asctime:     Sun Nov  6 08:49:37 1994


def parse_http_date(text, now=None):
    t = ' '.join(text.split())             # asctime pads single-digit days with a space
    for fmt in _FORMATS:
        try:
            d = datetime.strptime(t, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        if fmt.startswith('%A') and now is not None and d.year > now.year + 50:
            d = d.replace(year=d.year - 100)  # RFC 9110: a two-digit year more than 50 years ahead is in the past
        return d
    return None


def retry_after_seconds(value, now, server_date=None, cap=300.0):
    """Return the delay in seconds (0 <= delay <= cap), or None when the value cannot be used.

    now: the client's current time (aware datetime). server_date: the response's Date header, if any.
    """
    if value is None:
        return None
    m = _DIGITS.match(value)
    if m:
        return min(float(int(m.group(1))), cap)
    at = parse_http_date(value, now)
    if at is None:
        return None
    reference = parse_http_date(server_date, now) if server_date else None
    delay = (at - (reference or now)).total_seconds()
    return min(max(delay, 0.0), cap)


def next_wait(value, now, attempt, rng, server_date=None, cap=300.0, base=0.5, backoff_cap=30.0):
    """The wait before the next attempt: honour Retry-After when usable, else capped exponential backoff.
    Jitter is added in both cases (up to 10 percent, or full jitter for backoff) so clients do not return together.
    Jitter on a hint never shortens it and never pushes the wait past the cap."""
    hinted = retry_after_seconds(value, now, server_date, cap)
    if hinted is not None:
        return round(hinted + rng.random() * min(0.1 * hinted, cap - hinted), 3), 'retry-after'
    return round(rng.random() * min(backoff_cap, base * 2 ** attempt), 3), 'backoff'
