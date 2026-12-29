"""Split one whole-number amount over weighted lines, and take shares back unit by unit. Author: Sandeep Belgavi.

Amounts are integers in the smallest unit. Weights are integers. No floating point is used.
Run: python split.py            (tables of the guide)
     python split.py --vectors  (test vectors for the lab)
"""
import itertools
import json
import sys

METHODS = ("round_each", "round_last", "floor_last", "largest_remainder", "cumulative")
REVERSALS = ("per_unit", "running_total")


def round_div(a, b):
    """a / b rounded to a whole number, halves up. For a >= 0 and b > 0."""
    return (2 * a + b) // (2 * b)


def split(amount, weights, method="largest_remainder"):
    if method not in METHODS or amount < 0 or not weights or min(weights) < 0 or sum(weights) == 0:
        raise ValueError("invalid split")
    total = sum(weights)
    if method == "round_each":
        return [round_div(amount * w, total) for w in weights]
    if method == "round_last":
        parts = [round_div(amount * w, total) for w in weights[:-1]]
        return parts + [amount - sum(parts)]
    if method == "floor_last":
        parts = [amount * w // total for w in weights[:-1]]
        return parts + [amount - sum(parts)]
    if method == "cumulative":
        parts, seen, given = [], 0, 0
        for w in weights:
            seen += w
            upto = round_div(amount * seen, total)
            parts.append(upto - given)
            given = upto
        return parts
    parts = [amount * w // total for w in weights]
    # The remainders decide who gets the missing units; the earlier line wins a tie.
    order = sorted(range(len(weights)), key=lambda i: (-(amount * weights[i] % total), i))
    for i in order[:amount - sum(parts)]:
        parts[i] += 1
    return parts


def reverse(share, units, method="running_total"):
    """Amounts given back when the units of one line come back one at a time."""
    if method not in REVERSALS or units < 1 or share < 0:
        raise ValueError("invalid reversal")
    if method == "per_unit":
        return [round_div(share, units)] * units
    return [round_div(share * k, units) - round_div(share * (k - 1), units) for k in range(1, units + 1)]


def judge(amount, weights, method):
    parts, total = split(amount, weights, method), sum(weights)
    return {"parts": parts, "sum_ok": sum(parts) == amount, "negative": min(parts) < 0,
            "within_one": all(abs(p * total - amount * w) < total for p, w in zip(parts, weights))}


def grid():
    """Every amount from 1 to 60 on every combination of three or four weights from 1 to 5."""
    for n in (3, 4):
        for weights in itertools.product(range(1, 6), repeat=n):
            for amount in range(1, 61):
                yield amount, list(weights)


def shrinking_parts():
    """How often one more unit in the amount makes some part smaller: weights 1 to 5 on three lines, amounts 1 to 59."""
    out = {}
    for m in ("largest_remainder", "cumulative"):
        steps = [(split(a, w, m), split(a + 1, w, m)) for w in map(list, itertools.product(range(1, 6), repeat=3)) for a in range(1, 60)]
        out[m] = (sum(any(y < x for x, y in zip(p, q)) for p, q in steps), len(steps))
    return out


def vectors():
    out = []
    for amount, weights in itertools.product((0, 1, 2, 7, 100, 101, 1000), ([1, 1, 1, 1], [1, 1, 1, 0], [5, 3, 2, 1], [30, 30, 25, 15], [999, 1, 1, 1], [0, 0, 7, 0])):
        for method in METHODS:
            for line, units, reversal in ((1, 3, "per_unit"), (3, 4, "running_total")):
                parts = split(amount, weights, method)
                back = reverse(parts[line - 1], units, reversal) if parts[line - 1] >= 0 else None
                out.append([{"amount": amount, "w1": weights[0], "w2": weights[1], "w3": weights[2], "w4": weights[3], "method": method, "line": line, "units": units, "reversal": reversal}, parts, back])
    return out


def main():
    for amount, weights in ((100, [1, 1, 1]), (2, [1, 1, 1, 1]), (1000, [30, 30, 25, 15]), (101, [5, 3, 2, 1])):
        print("amount", amount, "weights", weights)
        for m in METHODS:
            j = judge(amount, weights, m)
            print(f"  {m:18}{j['parts']}  sum {sum(j['parts'])}{'' if j['sum_ok'] else '  WRONG SUM'}{'  NEGATIVE' if j['negative'] else ''}")
    rows = list(grid())
    print("grid", len(rows), "splits")
    for m in METHODS:
        js = [judge(a, w, m) for a, w in rows]
        print(f"  {m:18}wrong sum {sum(not j['sum_ok'] for j in js):6}  negative part {sum(j['negative'] for j in js):6}  a part off by one or more {sum(not j['within_one'] for j in js):6}")
    print("order of the lines")
    for m in METHODS:
        print(f"  {m:18}{split(100, [1, 1, 1], m)} and for weights 3, 1, 1 / 1, 1, 3: {split(7, [3, 1, 1], m)} {split(7, [1, 1, 3], m)}")
    print("one more unit can shrink a part: weights 1, 3, 3 with amount 3 and 4:", split(3, [1, 3, 3]), split(4, [1, 3, 3]))
    for m, (n, of) in shrinking_parts().items():
        print(f"  {m:18}{n} of {of} steps")
    print("ten amounts of 10 over three equal lines:", [10 * x for x in split(10, [1, 1, 1])], " one amount of 100:", split(100, [1, 1, 1]))
    print("give back a share of 100 for 3 units, one at a time")
    for r in REVERSALS:
        print(f"  {r:14}{reverse(100, 3, r)}  sum {sum(reverse(100, 3, r))}")
    print("give back a share of 50 for 4 units, one at a time")
    for r in REVERSALS:
        print(f"  {r:14}{reverse(50, 4, r)}  sum {sum(reverse(50, 4, r))}")


if __name__ == "__main__":
    if "--vectors" in sys.argv:
        print(json.dumps(vectors(), separators=(",", ":")))
    else:
        main()
