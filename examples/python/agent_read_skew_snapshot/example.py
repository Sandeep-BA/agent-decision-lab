"""Author: Sandeep Belgavi.

Read skew across agent tool calls: an agent reads several tools one after another while
transactions that touch every one of those records keep committing. Compares separate reads,
validate-and-re-read, one snapshot for every read, and an atomic case-level version check on
the write. Integer arithmetic only; the same model drives the aicassindra.com lab, so every
figure in the article can be reproduced here. Synthetic data; no database or model is contacted.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
MODES = ("separate", "validate", "snapshot")
CHECKS = ("none", "version")


def rng(seed):
    """Park-Miller minimal standard generator (same sequence as the lab's JavaScript)."""
    s = seed % 2147483647
    if s <= 0:
        s += 2147483646

    def nxt():
        nonlocal s
        s = s * 16807 % 2147483647
        return s

    return nxt


def pct(n, d):
    if d == 0:
        return "0.0%"
    return f"{((2000 * n + d) // (2 * d)) / 10:.1f}%"


def _int(p, key, lo, hi):
    v = p.get(key)
    if isinstance(v, bool) or not isinstance(v, int) or not lo <= v <= hi:
        raise ValueError(f"{key} must be a whole number from {lo} to {hi}")
    return v


def commit_times(case_no, rate_per_min, horizon):
    """Commit times in ms for one case; gaps are uniform on 1..2*mean."""
    nxt = rng(1000 + case_no)
    mean = 60000 // rate_per_min
    out, t = [], 0
    while True:
        t += 1 + nxt() % (2 * mean)
        if t > horizon:
            return out
        out.append(t)


def run(p):
    q = {
        "cases": _int(p, "cases", 1, 2000),
        "rate": _int(p, "rate", 1, 600),
        "tools": _int(p, "tools", 2, 6),
        "gap": _int(p, "gap", 0, 60000),
        "think": _int(p, "think", 0, 120000),
        "retries": _int(p, "retries", 0, 5),
        "mode": p.get("mode"),
        "commitCheck": p.get("commitCheck"),
    }
    if q["mode"] not in MODES:
        raise ValueError("mode must be separate, validate or snapshot")
    if q["commitCheck"] not in CHECKS:
        raise ValueError("commitCheck must be none or version")
    span = (q["tools"] - 1) * q["gap"]
    horizon = (q["retries"] + 1) * span + q["think"] + span + 1
    m = dict(mixedPlans=0, mixedApplied=0, staleApplied=0, rejected=0, gaveUp=0, clean=0, toolReads=0)
    rows = []
    for c in range(1, q["cases"] + 1):
        commits = commit_times(c, q["rate"], horizon)

        def within(a, b):
            return sum(1 for t in commits if a < t <= b)

        start = attempt = 0
        mixed = False
        if q["mode"] == "snapshot":
            m["toolReads"] += q["tools"]
        else:
            while True:
                m["toolReads"] += q["tools"]
                mixed = within(start, start + span) > 0
                if not mixed or q["mode"] == "separate" or attempt >= q["retries"]:
                    break
                attempt += 1
                start += span
        decide_at = start + span + q["think"]
        basis = 0 if q["mode"] == "snapshot" else start
        changed = within(basis, decide_at) > 0
        if mixed:
            m["mixedPlans"] += 1
        if mixed and q["mode"] == "validate":
            m["gaveUp"] += 1
            outcome = f"gave up: still mixed after {attempt} re-reads"
        elif changed and q["commitCheck"] == "version":
            # Atomic compare of the case version seen at the plan basis with the write.
            m["rejected"] += 1
            outcome = "write rejected: version moved, re-plan"
        elif mixed:
            m["mixedApplied"] += 1
            outcome = "acted on a mixed view"
        elif changed:
            m["staleApplied"] += 1
            outcome = "stale write applied"
        else:
            m["clean"] += 1
            outcome = "consistent and current"
        rows.append({"case": f"CASE-{4000 + c}", "commitsInWindow": within(basis, decide_at),
                     "reread": attempt, "mixed": "yes" if mixed else "no", "decideAtMs": decide_at, "outcome": outcome})
    m["mixedRate"] = pct(m["mixedPlans"], q["cases"])
    return {"inputs": q, "metrics": m, "rows": rows}


def load_fixtures():
    return json.loads((HERE / "fixtures.json").read_text(encoding="utf-8"))["scenarios"]


def summary():
    return {name: run(p)["metrics"] for name, p in load_fixtures().items()}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[2])
    ap.add_argument("--write", action="store_true", help="refresh expected.json")
    ap.add_argument("--rows", metavar="SCENARIO", help="print per-case rows for one scenario")
    a = ap.parse_args(argv)
    if a.rows:
        for r in run(load_fixtures()[a.rows])["rows"]:
            print(json.dumps(r))
        return 0
    out = summary()
    text = json.dumps(out, indent=2) + "\n"
    if a.write:
        (HERE / "expected.json").write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
