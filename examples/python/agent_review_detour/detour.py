"""Review detour router and tick simulation. Author: Sandeep Belgavi."""
from dataclasses import dataclass

ROWS = [("refund", 800, 0), ("address", 0, 0), ("exchange", 0, 0), ("refund", 3400, 1), ("refund", 450, 0),
        ("address", 0, 0), ("refund", 1200, 0), ("exchange", 0, 0), ("refund", 3900, 1), ("refund", 600, 0),
        ("address", 0, 0), ("refund", 2100, 0), ("exchange", 0, 1), ("refund", 300, 0), ("refund", 4200, 1),
        ("address", 0, 0), ("refund", 950, 0), ("refund", 1500, 0), ("exchange", 0, 0), ("refund", 700, 0),
        ("address", 0, 0), ("refund", 3100, 1), ("refund", 500, 0), ("exchange", 0, 0), ("refund", 1800, 0),
        ("refund", 2600, 0), ("refund", 5000, 1), ("address", 0, 0), ("refund", 400, 0), ("refund", 1100, 0)]
DECISIONS = [{"id": f"CASE-{6001 + i}", "tick": i + 1, "kind": k, "amount": a, "wrong": bool(w)} for i, (k, a, w) in enumerate(ROWS)]


@dataclass(frozen=True)
class Config:
    detour: bool = True
    entry: str = "refunds"          # all, refunds, amount
    amount_min: int = 2000
    throughput: int = 5             # reviews per 10 ticks
    max_wait: int = 6
    timeout_policy: str = "release" # release or hold
    exit_streak: int = 0            # 0 = manual exit only


def matches(d, cfg):
    if cfg.entry == "all":
        return True
    return d["kind"] == "refund" and (cfg.entry == "refunds" or d["amount"] >= cfg.amount_min)


def simulate(cfg=Config()):
    queue, trace = [], []
    m = dict(detoured=0, bypassed=0, reviewed=0, caught=0, escaped=0, released=0, overdue=0, max_queue=0, longest_wait=0)
    active, credit, streak, off_at, t = cfg.detour, 0, 0, None, 0
    while t < 30 or (queue and (cfg.throughput > 0 or cfg.timeout_policy == "release")):
        t += 1
        if t <= 30:
            d = DECISIONS[t - 1]
            if active and matches(d, cfg):
                queue.append({"d": d, "since": t, "overdue": False}); m["detoured"] += 1
                m["max_queue"] = max(m["max_queue"], len(queue)); trace.append((t, "detoured", d["id"]))
            else:
                m["bypassed"] += 1
                if d["wrong"]:
                    m["escaped"] += 1; trace.append((t, "escaped", d["id"]))
        credit = credit + cfg.throughput if queue else min(credit + cfg.throughput, 10)
        while credit >= 10 and queue:
            credit -= 10; q = queue.pop(0); w = t - q["since"]
            m["reviewed"] += 1; m["longest_wait"] = max(m["longest_wait"], w)
            if q["d"]["wrong"]:
                m["caught"] += 1; streak = 0; trace.append((t, "caught", q["d"]["id"]))
            else:
                streak += 1; trace.append((t, "approved", q["d"]["id"]))
                if active and cfg.exit_streak and streak >= cfg.exit_streak:
                    active, off_at = False, t; trace.append((t, "detour_off", streak))
        keep = []
        for q in queue:
            if t - q["since"] < cfg.max_wait:
                keep.append(q); continue
            if cfg.timeout_policy == "release":
                m["released"] += 1
                if q["d"]["wrong"]:
                    m["escaped"] += 1
                trace.append((t, "released", q["d"]["id"]))
            else:
                if not q["overdue"]:
                    q["overdue"] = True; m["overdue"] += 1
                keep.append(q)
        queue[:] = keep
        m["max_queue"] = max(m["max_queue"], len(queue))
    m.update(still_waiting=len(queue), still_waiting_wrong=sum(q["d"]["wrong"] for q in queue), detour_off_at=off_at, end_tick=t, trace=trace)
    return m
