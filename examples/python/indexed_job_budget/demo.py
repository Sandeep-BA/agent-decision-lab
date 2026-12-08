"""Indexed Job retry budgets: one global backoffLimit versus backoffLimitPerIndex.

Author: Sandeep Belgavi. Synthetic, offline model. It replays a fixed script of
pod outcomes per index against two Job specs and reports what the Job controller
would conclude. It is a teaching model of the documented rules, not the
controller: there is no back-off delay, no pod scheduling and no termination lag.
Time advances in rounds; each round starts up to `parallelism` pending indexes,
lowest index first, and every started pod finishes in the same round.

Documented rules modelled (Kubernetes Job docs, "Pod backoff failure policy" and
"Backoff limit per index"):
- backoffLimit defaults to 6; with backoffLimitPerIndex set it defaults to MaxInt32.
- Global mode: the Job fails once failed pods exceed backoffLimit; running pods stop.
- Per-index mode: an index fails once its failed pods exceed backoffLimitPerIndex;
  a failing index does not interrupt others; the Job is Failed if any index failed.
- maxFailedIndexes: when failed indexes exceed it, remaining pods are terminated.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

MAX_INT32 = 2147483647


def outcome_for(script: dict, index: int, attempt: int) -> str:
    """'ok' or 'fail' for the given attempt (0-based) of an index."""
    plan = script.get(str(index), ["ok"])
    if plan == ["always_fail"]:
        return "fail"
    return plan[attempt] if attempt < len(plan) else plan[-1]


def index_ranges(indexes: list[int]) -> str:
    """Format indexes the way Job status does, for example "0-9,42"."""
    parts, run_start, prev = [], None, None
    for i in sorted(indexes):
        if run_start is None:
            run_start = prev = i
        elif i == prev + 1:
            prev = i
        else:
            parts.append(str(run_start) if run_start == prev else f"{run_start}-{prev}")
            run_start = prev = i
    if run_start is not None:
        parts.append(str(run_start) if run_start == prev else f"{run_start}-{prev}")
    return ",".join(parts)


def run(spec: dict, script: dict) -> dict:
    completions = spec["completions"]
    parallelism = spec["parallelism"]
    per_index = spec.get("backoffLimitPerIndex")
    backoff = spec.get("backoffLimit", MAX_INT32 if per_index is not None else 6)
    max_failed = spec.get("maxFailedIndexes")

    attempts = {i: 0 for i in range(completions)}
    failures = {i: 0 for i in range(completions)}
    pending = list(range(completions))
    completed: list[int] = []
    failed_indexes: list[int] = []
    pods = failed_pods = rounds = 0
    stopped = None
    trace = []

    while pending and stopped is None:
        rounds += 1
        batch, pending = pending[:parallelism], pending[parallelism:]
        retry = []
        for i in batch:
            result = outcome_for(script, i, attempts[i])
            attempts[i] += 1
            pods += 1
            if result == "ok":
                completed.append(i)
                continue
            failed_pods += 1
            failures[i] += 1
            if per_index is not None and failures[i] > per_index:
                failed_indexes.append(i)
            else:
                retry.append(i)
        pending = retry + pending if spec.get("retry_first") else pending + retry
        trace.append({"round": rounds, "started": batch, "failed_pods_total": failed_pods,
                      "failed_indexes": sorted(failed_indexes)})
        if per_index is None and failed_pods > backoff:
            stopped = "BackoffLimitExceeded"
        elif max_failed is not None and len(failed_indexes) > max_failed:
            stopped = "MaxFailedIndexesExceeded"

    never_run = sorted(i for i in pending if attempts[i] == 0)
    if stopped:
        status = "Failed"
        reason = stopped
    elif failed_indexes:
        status, reason = "Failed", "FailedIndexes"
    else:
        status, reason = "Complete", None
    return {
        "status": status,
        "reason": reason,
        "completed_indexes": len(completed),
        "failed_indexes": index_ranges(failed_indexes),
        "unfinished_indexes": completions - len(completed) - len(failed_indexes),
        "never_started": len(never_run),
        "pods_created": pods,
        "failed_pods": failed_pods,
        "rounds": rounds,
        "trace": trace,
    }


def main(argv: list[str]) -> int:
    path = Path(argv[1]) if len(argv) > 1 else Path(__file__).with_name("fixtures.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    out = {}
    for case in data["cases"]:
        result = run(case["spec"], data["scripts"][case["script"]])
        result.pop("trace")
        out[case["name"]] = result
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
