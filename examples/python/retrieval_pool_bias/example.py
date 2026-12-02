"""Author: Sandeep Belgavi.

Pooling bias in retrieval evaluation: judgments come from the top-D documents of the pooled
systems, and unjudged documents count as not relevant unless the condensed list removes them
first. A candidate retriever B that finds documents the baseline A never surfaced can measure
worse than A while truly being better. Also provides judged_at_k and precision_at_k over plain
run/qrels dictionaries. Same integer model as the aicassindra.com lab. Synthetic data only.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent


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


def judged_at_k(run, qrels, k=10):
    """Share of the top-k documents, over all queries, that have any judgment."""
    seen = judged = 0
    for query, ranking in run.items():
        known = qrels.get(query, {})
        for doc in ranking[:k]:
            seen += 1
            judged += doc in known
    return judged / seen if seen else 0.0


def precision_at_k(run, qrels, k=10, condensed=False):
    """Unjudged documents count as not relevant unless condensed=True removes them first."""
    total = 0
    for query, ranking in run.items():
        known = qrels.get(query, {})
        ranked = [d for d in ranking if d in known] if condensed else ranking
        total += sum(1 for d in ranked[:k] if known.get(d, 0) > 0)
    return total / (k * len(run)) if run else 0.0


def _int(p, key, lo, hi):
    v = p.get(key)
    if isinstance(v, bool) or not isinstance(v, int) or not lo <= v <= hi:
        raise ValueError(f"{key} must be a whole number from {lo} to {hi}")
    return v


def build(p):
    """Return (inputs, runA, runB, true_qrels, judged_qrels) for a scenario."""
    q = {"queries": _int(p, "queries", 1, 500), "relevant": _int(p, "relevant", 1, 30),
         "hitsA": _int(p, "hitsA", 0, 10), "hitsB": _int(p, "hitsB", 0, 10),
         "sharedPct": _int(p, "sharedPct", 0, 100), "depth": _int(p, "depth", 1, 20),
         "pool": p.get("pool"), "scoring": p.get("scoring")}
    if q["pool"] not in ("A", "AB"):
        raise ValueError("pool must be A or AB")
    if q["scoring"] not in ("nonrelevant", "condensed"):
        raise ValueError("scoring must be nonrelevant or condensed")
    if q["hitsA"] > q["relevant"] or q["hitsB"] > q["relevant"]:
        raise ValueError("a system cannot find more relevant documents than exist")
    run_a, run_b, truth, judged = {}, {}, {}, {}
    for qi in range(1, q["queries"] + 1):
        nxt = rng(7000 + qi)

        def jitter(v):
            return max(0, min(10, v + nxt() % 3 - 1))

        h_a = min(jitter(q["hitsA"]), q["relevant"])
        h_b0 = min(jitter(q["hitsB"]), q["relevant"])
        shared = min(h_a, (h_b0 * q["sharedPct"] + 50) // 100)
        h_b = min(h_b0, shared + (q["relevant"] - h_a))
        rel_a = [f"r{i}" for i in range(1, h_a + 1)]
        rel_b = [f"r{i}" for i in range(1, shared + 1)] + [f"r{h_a + 1 + i}" for i in range(h_b - shared)]

        def rank(rel, tag):
            used, r = set(), [None] * 20
            for d in rel:
                while True:
                    s = nxt() % 14
                    if s not in used:
                        break
                used.add(s)
                r[s] = d
            n = 0
            for i in range(20):
                if r[i] is None:
                    n += 1
                    r[i] = f"{tag}-n{n}"
            return r

        qid = f"Q{qi}"
        run_a[qid], run_b[qid] = rank(rel_a, "a"), rank(rel_b, "b")
        truth[qid] = {f"r{i}": 1 for i in range(1, q["relevant"] + 1)}
        pool = set(run_a[qid][:q["depth"]])
        if q["pool"] == "AB":
            pool |= set(run_b[qid][:q["depth"]])
        judged[qid] = {d: (1 if d.startswith("r") else 0) for d in pool}
    return q, run_a, run_b, truth, judged


def run(p):
    q, run_a, run_b, truth, judged = build(p)
    cond = q["scoring"] == "condensed"
    n = 10 * q["queries"]
    true_a = round(precision_at_k(run_a, truth) * n)
    true_b = round(precision_at_k(run_b, truth) * n)
    meas_a = round(precision_at_k(run_a, judged, condensed=cond) * n)
    meas_b = round(precision_at_k(run_b, judged, condensed=cond) * n)
    hidden = flips = 0
    rows = []
    for qid in run_a:
        ta = precision_at_k({qid: run_a[qid]}, truth) * 10
        tb = precision_at_k({qid: run_b[qid]}, truth) * 10
        ma = precision_at_k({qid: run_a[qid]}, judged, condensed=cond) * 10
        mb = precision_at_k({qid: run_b[qid]}, judged, condensed=cond) * 10
        ta, tb, ma, mb = (round(x) for x in (ta, tb, ma, mb))
        hidden += sum(1 for d in run_b[qid][:10] if d.startswith("r") and d not in judged[qid])
        flip = (tb > ta and mb < ma) or (tb < ta and mb > ma)
        flips += flip
        rows.append({"query": qid, "trueA": ta, "trueB": tb, "measuredA": ma, "measuredB": mb,
                     "judgedInBTop10": sum(1 for d in run_b[qid][:10] if d in judged[qid]), "flipped": "yes" if flip else "no"})
    judged_b = round(judged_at_k(run_b, judged) * n)
    metrics = {"trueA": pct(true_a, n), "trueB": pct(true_b, n), "measuredA": pct(meas_a, n), "measuredB": pct(meas_b, n),
               "judgedAtTenB": pct(judged_b, n), "hiddenHitsB": hidden, "scoreDeltaHitsB": true_b - meas_b, "queriesFlipped": flips}
    return {"inputs": q, "metrics": metrics, "rows": rows}


def load_fixtures():
    return json.loads((HERE / "fixtures.json").read_text(encoding="utf-8"))["scenarios"]


def summary():
    return {name: run(p)["metrics"] for name, p in load_fixtures().items()}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Pooling bias in retrieval evaluation (synthetic).")
    ap.add_argument("--write", action="store_true", help="refresh expected.json")
    ap.add_argument("--rows", metavar="SCENARIO", help="print per-query rows for one scenario")
    a = ap.parse_args(argv)
    if a.rows:
        for r in run(load_fixtures()[a.rows])["rows"]:
            print(json.dumps(r))
        return 0
    text = json.dumps(summary(), indent=2) + "\n"
    if a.write:
        (HERE / "expected.json").write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
