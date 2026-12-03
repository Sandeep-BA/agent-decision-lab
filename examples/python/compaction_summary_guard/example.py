"""Accept a compaction summary only if it finished and contains visible text.

Author: Sandeep Belgavi. Original teaching example of the acceptance rule that ADK Java 1.16.0 added to
LlmEventSummarizer (commit 6c3381f, "skip compaction when the summary is unusable"), restated for any
framework with plain dictionaries. It is not ADK code. Adds an optional application-level check that
required facts appear in the summary. Standard library only; no model is called.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
COMPLETE = {"STOP", "FINISH_REASON_UNSPECIFIED"}


def usable(response):
    """Same two checks as the ADK fix: an accepted finish reason (or none) and one visible, non-blank text part."""
    reason = response.get("finishReason")
    finished = reason is None or reason in COMPLETE
    visible = any(not p.get("thought", False) and (p.get("text") or "").strip() for p in response.get("parts", []))
    return finished and visible


def missing_facts(summary_text, required):
    """Application-level check the framework cannot do: every required fact must be mentioned."""
    low = summary_text.casefold()
    return [f for f in required if f.casefold() not in low]


def compact(history, response, required=()):
    """Return (new_view, decision). The stored history is never modified; only the model's view changes."""
    if not usable(response):
        return list(history), "kept history: summary unusable"
    text = " ".join(p["text"] for p in response["parts"] if not p.get("thought") and p.get("text"))
    gaps = missing_facts(text, required)
    if gaps:
        return list(history), "kept history: summary omits " + ", ".join(gaps)
    return [{"role": "model", "text": text, "compacted": len(history)}], "compacted"


def load_fixtures():
    return json.loads((HERE / "fixtures.json").read_text(encoding="utf-8"))


def summary():
    fx = load_fixtures()
    out = {}
    for name, resp in fx["responses"].items():
        view, decision = compact(fx["history"], resp, fx["required_facts"])
        out[name] = {"usable": usable(resp), "decision": decision, "view_length": len(view)}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help="refresh expected.json")
    a = ap.parse_args(argv)
    s = summary()
    if a.write:
        (HERE / "expected.json").write_text(json.dumps(s, indent=2) + "\n", encoding="utf-8", newline="\n")
    for name, r in s.items():
        print(f"{name:22} usable={str(r['usable']):5} {r['decision']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
