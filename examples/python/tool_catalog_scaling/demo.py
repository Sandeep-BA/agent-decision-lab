"""Summarise a tool-selection run: accuracy per catalog size, prompt tokens and confusion pairs.

Author: Sandeep Belgavi. Reads a recording made by probe.py (two are included) and needs no server.
Usage: python demo.py [recording.json ...]
"""
from __future__ import annotations

import json
import statistics
import sys
from collections import Counter
from pathlib import Path

from catalog import CORE

HERE = Path(__file__).parent
DEFAULT_RUNS = ["recorded-run-qwen2.5-1.5b.json", "recorded-run-llama3.2-3b.json"]

STEP_TOOLS = {
    "order_help": ["get_order_status", "track_shipment", "start_return",
                   "get_return_status", "get_invoice", "update_shipping_address"],
    "catalog_help": ["search_books", "get_book_details", "check_stock"],
}


def tools_for(step: str, registry: dict) -> list[dict]:
    names = STEP_TOOLS[step]
    missing = [n for n in names if n not in registry]
    if missing:
        raise KeyError(f"step {step} names unknown tools: {missing}")
    return [registry[n] for n in names]


def summarise(run: dict) -> dict:
    sizes = sorted({r["size"] for r in run["rows"]})
    out = {"model": run["model"], "server": run["server"], "by_size": {}}
    for size in sizes:
        rows = [r for r in run["rows"] if r["size"] == size]
        wrong = [r for r in rows if r["chosen"] != r["gold"]]
        pairs = Counter(f"{r['gold']} -> {r['chosen']}" for r in wrong)
        out["by_size"][str(size)] = {
            "correct": len(rows) - len(wrong), "requests": len(rows),
            "median_prompt_tokens": statistics.median(r["prompt_tokens"] for r in rows),
            "confusions": dict(sorted(pairs.items())),
        }
    return out


def regression_check(run: dict, baseline: dict, allowed: set[str] | None = None) -> list[str]:
    """Fail if any size scores below the baseline, or a scoped step picks a tool outside its set."""
    problems = []
    current = summarise(run)["by_size"]
    for size, base in baseline["by_size"].items():
        got = current.get(size)
        if got is None:
            problems.append(f"size {size} missing from run")
        elif got["correct"] < base["correct"]:
            problems.append(f"size {size}: {got['correct']} correct, baseline {base['correct']}")
    if allowed is not None:
        for r in run["rows"]:
            if r["chosen"] is not None and r["chosen"] not in allowed and r["size"] == len(allowed):
                problems.append(f"size {r['size']}: chose {r['chosen']} outside the step's tools")
    return problems


def main(argv: list[str]) -> int:
    paths = argv[1:] or [str(HERE / p) for p in DEFAULT_RUNS]
    summaries = [summarise(json.loads(Path(p).read_text(encoding="utf-8"))) for p in paths]
    print(json.dumps(summaries, indent=2))
    return 0


if __name__ == "__main__":
    assert {t["function"]["name"] for t in CORE} == set(STEP_TOOLS["order_help"])
    sys.exit(main(sys.argv))
