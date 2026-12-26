"""Who may approve when approval rights are delegated. Offline model. Author: Sandeep Belgavi.

A refund case needs one approval. Geetha is the owner of the approval right. People may delegate the
right to someone else for a range of days and up to a limit. Two resolvers are compared:

naive:   follow the first active delegation of each person and trust the last delegation's own limit
checked: every link must be active, the smallest limit in the chain counts, and a chain that is too
         long, returns to an earlier person or reaches the requester goes to a queue
"""
import itertools
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWNER, OWNER_LIMIT = "Geetha", 1000
RESOLVERS = ("naive", "checked")
SHAPES = ("none", "single", "chain", "cycle", "to_requester")
AMOUNTS = (200, 600, 1500)
DAYS = (3, 8, 12)
DEPTHS = (1, 2, 3)
REQUESTER = "Tanishka"

# (from, to, first day, last day, limit)
D1 = ("Geetha", "Jenya", 5, 10, 800)
D2 = ("Jenya", "Dinky", 7, 14, 900)
GRAPHS = {
    "none": [],
    "single": [D1],
    "chain": [D1, D2],
    "cycle": [D1, ("Jenya", "Geetha", 7, 14, 900)],
    "to_requester": [D1, ("Jenya", REQUESTER, 7, 14, 900)],
}


def active(edges, person, day):
    return next((e for e in edges if e[0] == person and e[2] <= day <= e[3]), None)


def resolve(shape="chain", amount=600, day=8, depth=2, resolver="checked"):
    for name, value, allowed in (("shape", shape, SHAPES), ("resolver", resolver, RESOLVERS)):
        if value not in allowed:
            raise ValueError(f"{name} must be one of {allowed}")
    for name, value, low, high in (("amount", amount, 1, 5000), ("day", day, 1, 20), ("depth", depth, 0, 4)):
        if not isinstance(value, int) or not low <= value <= high:
            raise ValueError(f"{name} must be an integer from {low} to {high}")
    edges = GRAPHS[shape]
    person, limit, path, used, reason = OWNER, OWNER_LIMIT, [OWNER], [], ""
    while True:
        edge = active(edges, person, day)
        if edge is None:
            break
        if resolver == "naive":
            if len(used) >= 10:
                return result("not resolved", None, None, path, used, "ten hops without an end")
            person, limit = edge[1], edge[4]
            path.append(person)
            used.append(edge)
            continue
        if len(used) >= depth:
            reason = "the chain is longer than the allowed depth"
            break
        if edge[1] in path:
            reason = "the next delegation returns to " + edge[1]
            break
        if edge[1] == REQUESTER:
            reason = "the next delegate made the request"
            break
        person, limit = edge[1], min(limit, edge[4])
        path.append(person)
        used.append(edge)
    if not reason and amount > limit:
        reason = "the amount is above the limit"
    if reason:
        return result("sent to the queue", None, limit, path, used, reason)
    return result("may approve", person, limit, path, used, "")


def result(outcome, approver, limit, path, used, reason):
    return {"outcome": outcome, "approver": approver, "limit": limit, "path": path, "hops": len(used), "reason": reason}


def violations(r, shape, amount, day):
    """Independent audit of an answer, without using the resolver's own reasoning."""
    found = []
    if r["outcome"] == "not resolved":
        return ["no answer"]
    if r["approver"] is None:
        return found
    if r["approver"] == REQUESTER:
        found.append("the requester approves")
    allowed = OWNER_LIMIT
    for a, b in zip(r["path"], r["path"][1:]):
        edge = next(e for e in GRAPHS[shape] if e[0] == a and e[1] == b)
        allowed = min(allowed, edge[4])
        if not edge[2] <= day <= edge[3]:
            found.append("a delegation is not active")
    if amount > allowed:
        found.append("the amount is above a limit in the chain")
    return found


def grid():
    for shape, amount, day, depth, resolver in itertools.product(SHAPES, AMOUNTS + (850,), DAYS, DEPTHS, RESOLVERS):
        yield {"shape": shape, "amount": amount, "day": day, "depth": depth, "resolver": resolver}


def vectors():
    out = []
    for p in grid():
        r = resolve(**p)
        out.append([p, [r["outcome"], r["approver"], r["limit"], r["path"], r["hops"], r["reason"],
                        violations(r, p["shape"], p["amount"], p["day"])]])
    return out


def main():
    if "--vectors" in sys.argv:
        print(json.dumps(vectors(), separators=(",", ":")))
        return
    print("day 8, depth 2")
    for shape, amount in (("none", 600), ("single", 600), ("chain", 600), ("chain", 850), ("cycle", 600), ("to_requester", 600)):
        for resolver in RESOLVERS:
            r = resolve(shape, amount, 8, 2, resolver)
            bad = violations(r, shape, amount, 8)
            print(f"{shape:13}{amount:5} {resolver:8} {r['outcome']:18} {str(r['approver']):9} limit {str(r['limit']):5} "
                  f"path {' > '.join(r['path'][:4])}{' ...' if len(r['path']) > 4 else ''} | {r['reason'] or '-'} | {', '.join(bad) or 'no violation'}")
    print("chain, 600, day by day")
    for day in (4, 6, 8, 12):
        print(day, [(n, r["outcome"], r["approver"]) for n in RESOLVERS for r in [resolve("chain", 600, day, 2, n)]])
    total = {n: 0 for n in RESOLVERS}
    for p in grid():
        total[p["resolver"]] += bool(violations(resolve(**p), p["shape"], p["amount"], p["day"]))
    print("settings with a violation:", total, "of", len(list(grid())) // 2, "each")


if __name__ == "__main__":
    main()
