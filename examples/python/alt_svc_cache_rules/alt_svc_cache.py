"""Alt-Svc cache rules of an HTTP client that follows HTTP/3 advertisements. Author: Sandeep Belgavi.

A model of the cache rules that Micronaut core 5.3.2 documents for `follow-alt-svc` and implements in
AltSvcCache: the first request to an HTTPS origin goes over TCP; an Alt-Svc response header replaces
what is known for the origin; `clear`, or a max age used up by the response Age, removes it; `ma`
defaults to one day and is capped at seven days; an alternative on another host is ignored unless
other hosts are allowed. A QUIC connect that fails or is not up within min(connect timeout, 3 s) sends
the request over TCP and skips the alternative for 5 minutes, doubling per further failure up to a day.

This is not Micronaut code and opens no sockets. The lab on aicassindra.com runs the same rules in
JavaScript (daily-20261215-model.js).
"""
from __future__ import annotations

import argparse
import json

DAY, WEEK, BROKEN = 86400, 7 * 86400, 300
DEFAULTS = dict(udp="blocked_from", block_from=6, advertise="every", ma=DAY, age=0, alt_host="same",
                other_hosts=False, clear_at=0, requests=24, interval_min=10, connect_timeout_ms=3000)


def parse_alt_svc(value: str, origin_host: str) -> tuple[str, int, int] | None:
    """Return (host, port, max_age) of the first h3 alternative, or None. Handles the common forms only."""
    for part in value.split(","):
        params = [x.strip() for x in part.split(";")]
        proto, _, authority = params[0].partition("=")
        if proto.strip() != "h3" or not authority:
            continue
        authority = authority.strip().strip('"')
        host, _, port = authority.rpartition(":")
        if not port.isdigit():
            continue
        ma = DAY
        for prm in params[1:]:
            k, _, v = prm.partition("=")
            if k.strip() == "ma" and v.strip().isdigit():
                ma = int(v.strip())
        return (host or origin_host, int(port), ma)
    return None


def simulate(**overrides) -> dict:
    p = {**DEFAULTS, **overrides}
    if p["udp"] not in ("open", "blocked", "blocked_from"):
        raise ValueError("udp must be open, blocked or blocked_from")
    if p["advertise"] not in ("every", "first") or p["alt_host"] not in ("same", "other"):
        raise ValueError("advertise must be every or first; alt_host must be same or other")
    timeout_ms = min(p["connect_timeout_ms"], 3000)
    origin = "help.bookstore.example"
    header = ('h3=":443"' if p["alt_host"] == "same" else 'h3="edge.example.net:443"') + ("" if p["ma"] == DAY else f"; ma={p['ma']}")
    alt = broken = None
    h3 = tcp = fallbacks = added_ms = marked = longest = 0
    log = []
    for i in range(1, p["requests"] + 1):
        now = (i - 1) * p["interval_min"] * 60
        route = "tcp"
        if alt and now >= alt["expires"]:
            alt = None
            log.append((i, "expire"))
        if alt:
            if broken and now < broken["until"]:
                log.append((i, "skip"))
            else:
                blocked = p["udp"] == "blocked" or (p["udp"] == "blocked_from" and i >= p["block_from"])
                if blocked:
                    failures = broken["failures"] + 1 if broken else 1
                    dur = min(DAY, BROKEN * 2 ** min(failures - 1, 20))
                    broken = {"until": now + dur, "failures": failures}
                    marked += 1
                    fallbacks += 1
                    added_ms += timeout_ms
                    longest = max(longest, dur)
                    log.append((i, f"fallback, skip {dur} s"))
                else:
                    route = "h3"
                    broken = None
        if route == "h3":
            h3 += 1
        else:
            tcp += 1
        value = "clear" if p["clear_at"] == i else header if (p["advertise"] == "every" or i == 1) else None
        if value == "clear":
            alt = None
            log.append((i, "clear"))
        elif value:
            host, _, ma = parse_alt_svc(value, origin)
            usable = host == origin or p["other_hosts"]
            remaining = min(ma, WEEK) - p["age"]
            if not usable:
                alt = None
                log.append((i, "ignore other host"))
            elif remaining <= 0:
                alt = None
                log.append((i, "remove"))
            else:
                if not alt:
                    log.append((i, f"remember {remaining} s"))
                alt = {"expires": now + remaining}
    outcome = "fallback_delays" if fallbacks else "http3_used" if h3 else "tcp_only"
    return {"outcome": outcome, "h3": h3, "tcp": tcp, "fallbacks": fallbacks, "added_delay_ms": added_ms,
            "marked_broken": marked, "longest_broken_s": longest, "remembered": alt is not None,
            "effective_timeout_ms": timeout_ms, "events": log}


SCENARIOS = {
    "default": {},
    "udp_open": {"udp": "open"},
    "udp_blocked": {"udp": "blocked"},
    "other_host": {"alt_host": "other"},
    "other_host_allowed": {"alt_host": "other", "other_hosts": True, "udp": "open"},
    "ma_zero": {"ma": 0, "udp": "open"},
    "first_only_ma_3600_age_600": {"advertise": "first", "ma": 3600, "age": 600, "udp": "open"},
    "clear_on_5": {"clear_at": 5, "udp": "open"},
    "long_connect_timeout": {"connect_timeout_ms": 10000},
}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    rows = {k: simulate(**v) for k, v in SCENARIOS.items()}
    if args.json:
        print(json.dumps(rows, indent=1))
        return
    for k, r in rows.items():
        print(f"{k:28} {r['outcome']:16} h3={r['h3']:2} tcp={r['tcp']:2} fallbacks={r['fallbacks']} "
              f"added={r['added_delay_ms']} ms longest_skip={r['longest_broken_s']} s")


if __name__ == "__main__":
    main()
