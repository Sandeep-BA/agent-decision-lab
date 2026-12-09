"""Check MCP TypeScript SDK probe results for the 2.5.0 behaviour changes. Author: Sandeep Belgavi.

Reads the JSON written by probe/probe.mjs (recorded copies are in recorded/) and reports:
- whether a structuredContent-only tool result gained a text block, and whether it equals the JSON;
- whether an explicit `content: []` stayed empty;
- whether the server saw a valid W3C traceparent in _meta, and whether client and server spans of
  each tools/call share one trace.
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

TRACEPARENT = re.compile(r"^00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$")
STRUCTURED = {"caseId": "CASE-4102", "status": "awaiting_return", "refundDue": 18.5}
CLIENT, SERVER = 2, 1  # OpenTelemetry SpanKind values in the probe output


def check(result: dict) -> dict:
    content = result["structuredOnly_content"]
    text_block = len(content) == 1 and content[0].get("type") == "text"
    text_matches = text_block and json.loads(content[0]["text"]) == STRUCTURED
    meta = result.get("serverSawMeta") or {}
    tp = meta.get("traceparent")
    m = TRACEPARENT.match(tp) if isinstance(tp, str) else None
    joined, separate = [], []
    if result.get("spans"):
        by_name = defaultdict(dict)
        for s in result["spans"]:
            by_name[s["name"]][s["kind"]] = s["traceId"]
        for name, kinds in sorted(by_name.items()):
            if not name.startswith("tools/call"):
                continue
            (joined if kinds.get(CLIENT) and kinds.get(CLIENT) == kinds.get(SERVER) else separate).append(name)
    return {
        "sdk": result["sdkVersion"],
        "structured_only_gets_text_block": text_block,
        "text_block_equals_structured_content": bool(text_matches),
        "explicit_empty_content_kept": result["explicitEmpty_content"] == [],
        "server_saw_traceparent": m is not None,
        "traceparent_trace_matches_call_span": bool(m and result.get("spans") and any(
            s["name"] == "tools/call return_status" and m.group(1).startswith(s["traceId"]) for s in result["spans"])),
        "tool_calls_with_one_trace": joined,
        "tool_calls_with_split_trace": separate,
    }


def main(paths: list[str]) -> list[dict]:
    return [{"file": Path(p).name, **check(json.loads(Path(p).read_text(encoding="utf-8")))} for p in paths]


if __name__ == "__main__":
    here = Path(__file__).parent
    files = sys.argv[1:] or [str(here / "recorded" / n) for n in
                             ("result-2.4.0.json", "result-2.5.0.json", "result-2.5.0-otel.json")]
    print(json.dumps(main(files), indent=2))
