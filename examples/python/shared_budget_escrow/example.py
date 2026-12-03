"""Shared agent budget: check-then-act, a central conditional decrement, escrow and escrow with reclaim.

Author: Sandeep Belgavi. Original teaching example; a line-for-line port of the lab model
(labs/_shared/daily-20261203-model.js, function escrow) using integer arithmetic, so both give the
same figures. Also shows the reservation tool an agent should call, on SQLite. All data is synthetic.
"""
import argparse
import json
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).parent
STRATEGIES = ("checkthenact", "central", "escrow", "rebalance")
LIMITS = (
    "Requests are handled one at a time in arrival order; real workers interleave and retry.",
    "Amounts, arrivals and worker assignment are synthetic; no database, queue or model is contacted.",
    "A reclaim is modeled as instantaneous; in a real system it is a coordinated transfer that can itself fail.",
)


def rng(seed):
    """Park-Miller generator, identical to the lab's JavaScript."""
    s = seed % 2147483647
    if s <= 0:
        s += 2147483646

    def nxt():
        nonlocal s
        s = s * 16807 % 2147483647
        return s
    return nxt


def whole(p, key, lo, hi):
    v = p[key]
    if isinstance(v, bool) or not isinstance(v, int) or not lo <= v <= hi:
        raise ValueError(f"{key} must be a whole number from {lo} to {hi}")
    return v


def requests_for(q):
    nxt, t, out = rng(7000 + q["requests"]), 0, []
    for i in range(1, q["requests"] + 1):
        t += 1 + nxt() % (2 * q["gapMs"])
        amount = 1 + nxt() % (2 * q["meanAmount"] - 1)
        out.append({"n": i, "t": t, "amount": amount, "worker": nxt() % q["workers"]})
    return out


def run(p):
    q = {"strategy": p["strategy"], "requests": whole(p, "requests", 1, 2000), "budget": whole(p, "budget", 100, 1000000),
         "workers": whole(p, "workers", 1, 32), "meanAmount": whole(p, "meanAmount", 1, 1000),
         "gapMs": whole(p, "gapMs", 1, 60000), "thinkMs": whole(p, "thinkMs", 0, 120000),
         "initialPct": whole(p, "initialPct", 0, 100), "refill": whole(p, "refill", 1, 100000)}
    if q["strategy"] not in STRATEGIES:
        raise ValueError("Strategy must be checkthenact, central, escrow or rebalance")
    reqs = requests_for(q)
    split = q["strategy"] in ("escrow", "rebalance")
    share = (q["budget"] * q["initialPct"] // 100) // q["workers"]
    local = [share if split else 0] * q["workers"]
    central = q["budget"] - sum(local)
    spent = approved = approved_amount = rejected = false_rejects = shared_ops = 0
    op_times, pending, rows = [], [], []
    for r in reqs:
        note = ""
        if q["strategy"] == "checkthenact":
            while pending and pending[0][0] <= r["t"]:
                spent += pending.pop(0)[1]
            seen = q["budget"] - spent
            shared_ops += 1
            op_times.append(r["t"])
            if seen >= r["amount"]:
                pending.append((r["t"] + q["thinkMs"], r["amount"]))
                approved += 1
                approved_amount += r["amount"]
                outcome = "approved"
            else:
                rejected += 1
                outcome = "rejected"
            note = f"read {seen} remaining"
        elif q["strategy"] == "central":
            shared_ops += 1
            op_times.append(r["t"])
            if central >= r["amount"]:
                central -= r["amount"]
                approved += 1
                approved_amount += r["amount"]
                outcome, note = "approved", f"conditional decrement, {central} left"
            else:
                rejected += 1
                outcome, note = "rejected", f"conditional decrement refused, {central} left"
        else:
            w = r["worker"]
            if local[w] >= r["amount"]:
                local[w] -= r["amount"]
                approved += 1
                approved_amount += r["amount"]
                outcome, note = "approved", f"local escrow, worker {w} has {local[w]} left"
            else:
                need = r["amount"] - local[w]
                shared_ops += 1
                op_times.append(r["t"])
                if central < need and q["strategy"] == "rebalance":
                    for k in range(q["workers"]):
                        if k != w and local[k] > 0:
                            central += local[k]
                            local[k] = 0
                            shared_ops += 1
                            op_times.append(r["t"])
                    note = "reclaimed unused allocations; "
                if central >= need:
                    grant = min(central, max(q["refill"], need))
                    central -= grant
                    local[w] += grant - r["amount"]
                    approved += 1
                    approved_amount += r["amount"]
                    outcome = "approved"
                    note += f"refill {grant} from the shared pool"
                else:
                    rejected += 1
                    anywhere = central + sum(local)
                    if anywhere >= r["amount"]:
                        false_rejects += 1
                        outcome = "rejected, budget stranded"
                        note += f"{anywhere} remained, but not with worker {w}"
                    else:
                        outcome = "rejected"
                        note += "budget exhausted"
        rows.append({"request": f"CASE-{6000 + r['n']}", "atMs": r["t"], "worker": r["worker"],
                     "amount": r["amount"], "outcome": outcome, "note": note})
    spent += sum(a for _, a in pending)
    if q["strategy"] != "checkthenact":
        spent = approved_amount
    peak = j = 0
    for i in range(len(op_times)):
        while op_times[i] - op_times[j] >= 1000:
            j += 1
        peak = max(peak, i - j + 1)
    metrics = {"approved": approved, "approvedAmount": approved_amount, "overspend": max(0, spent - q["budget"]),
               "rejected": rejected, "falseRejects": false_rejects, "sharedOps": shared_ops,
               "peakSharedPerSecond": peak, "stranded": sum(local) if split else 0}
    return {"inputs": q, "metrics": metrics, "rows": rows, "limits": list(LIMITS)}


# The reservation tool an agent calls: grant or refuse atomically, idempotent on the case id.
def setup(db, day, budget):
    db.execute("CREATE TABLE IF NOT EXISTS pool (day TEXT PRIMARY KEY, remaining INTEGER NOT NULL CHECK (remaining >= 0))")
    db.execute("CREATE TABLE IF NOT EXISTS grants (case_id TEXT PRIMARY KEY, day TEXT, amount INTEGER)")
    db.execute("INSERT OR IGNORE INTO pool VALUES (?, ?)", (day, budget))


def reserve(db, day, case_id, amount):
    with db:
        if db.execute("SELECT 1 FROM grants WHERE case_id = ?", (case_id,)).fetchone():
            return "already granted"
        cur = db.execute("UPDATE pool SET remaining = remaining - ? WHERE day = ? AND remaining >= ?", (amount, day, amount))
        if cur.rowcount != 1:
            return "refused: budget exhausted"
        db.execute("INSERT INTO grants VALUES (?, ?, ?)", (case_id, day, amount))
        return "granted"


def load_fixtures():
    return json.loads((HERE / "fixtures.json").read_text(encoding="utf-8"))


def summary():
    return {name: run(p)["metrics"] for name, p in load_fixtures().items()}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rows", metavar="SCENARIO", help="print one JSON line per request for one scenario")
    ap.add_argument("--write", action="store_true", help="refresh expected.json")
    ap.add_argument("--reserve-demo", action="store_true", help="run the SQLite reservation tool on four requests")
    a = ap.parse_args(argv)
    if a.reserve_demo:
        db = sqlite3.connect(":memory:")
        setup(db, "2026-12-03", 50)
        print([reserve(db, "2026-12-03", c, 20) for c in ("CASE-6001", "CASE-6002", "CASE-6001", "CASE-6003")])
        return 0
    if a.rows:
        for row in run(load_fixtures()[a.rows])["rows"]:
            print(json.dumps(row))
        return 0
    s = summary()
    if a.write:
        (HERE / "expected.json").write_text(json.dumps(s, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(s, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
