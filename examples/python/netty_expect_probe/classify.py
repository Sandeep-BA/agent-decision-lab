"""Classify ExpectProbe output for Netty GHSA-q5q7-jv2r-2vfm and GHSA-w424-c27v-r9mr. Author: Sandeep Belgavi.

A scenario is "smuggles" when the request hidden in a rejected body reached the application
(inbound=GET /admin), and "forwards_userinfo" when an HTTP/2 :authority with userinfo became an
HTTP/1 Host header.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path


def parse(text: str) -> dict:
    out = {}
    for line in text.splitlines():
        if line.startswith("netty="):
            out["netty"] = line.split("=", 1)[1].strip()
            continue
        m = re.match(r"^([ABC]) .*?:\s+(.*)$", line)
        if m:
            fields = dict(re.findall(r"(\w+)=(\S+)", m.group(2)))
            out[m.group(1)] = {
                "status": int(fields["response"]),
                "connection_close_header": fields["connClose"] == "true",
                "smuggled_request_delivered": "inbound=GET /admin" in m.group(2),
                "channel_open": fields["open"] == "true",
            }
        m = re.match(r"^D :authority userinfo -> (.*)$", line)
        if m:
            out["D"] = {"forwards_userinfo": m.group(1).startswith("Host:"), "detail": m.group(1).strip()}
    return out


def verdict(parsed: dict) -> dict:
    smuggles = [k for k in "ABC" if parsed[k]["smuggled_request_delivered"]]
    return {
        "netty": parsed["netty"],
        "expect_scenarios_that_smuggle": smuggles,
        "close_on_failure_says_connection_close": parsed["C"]["connection_close_header"],
        "authority_userinfo_forwarded_as_host": parsed["D"]["forwards_userinfo"],
        "fixed": not smuggles and not parsed["D"]["forwards_userinfo"],
    }


if __name__ == "__main__":
    here = Path(__file__).parent
    files = sys.argv[1:] or [str(here / "recorded" / f"result-{v}.txt") for v in ("4.2.21.Final", "4.2.22.Final")]
    print(json.dumps([verdict(parse(Path(f).read_text(encoding="utf-8"))) for f in files], indent=2))
