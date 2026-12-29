"""Summarise the recorded answers. Author: Sandeep Belgavi. Run: python report.py"""
import json
from pathlib import Path

import tasks as t

HERE = Path(__file__).parent
TRUTH = [g for _, g in t.MESSAGES]


def load():
    return {r["model"]: r for r in (json.loads(p.read_text(encoding="utf-8")) for p in sorted(HERE.glob("recorded_*.json")))}


def parse_schema(answer, n):
    try:
        data = json.loads(answer)
    except json.JSONDecodeError:
        return [None] * n
    return [data.get(str(i)) for i in range(1, n + 1)]


def by_order(batches, parse):
    """One list of labels per order, in the order of MESSAGES. Two batches of eight make one order."""
    out = []
    for i in range(0, len(batches), 2):
        labels = [None] * len(TRUTH)
        for b in batches[i:i + 2]:
            for k, label in zip(b["order"], parse(b["answer"], len(b["order"]))):
                labels[k] = label
        out.append(labels)
    return out


def score(runs):
    return {"right of 16, per order": [sum(a == g for a, g in zip(o, TRUTH)) for o in runs], "no answer, per order": [o.count(None) for o in runs],
            "messages whose label depends on the order": sum(len({o[i] for o in runs}) > 1 for i in range(len(TRUTH)))}


def summary(rec):
    single = [t.parse_single(a) for a in rec["single"]]
    last = [(u["neighbours"], u["message"], t.parse_batch(u["answer"], 8)[7]) for u in rec["unclear"]]
    alone = [t.parse_single(a) for a in rec["unclear_single"]]
    return {"one per prompt, right of 16": sum(a == g for a, g in zip(single, TRUTH)), "one per prompt, same text twice": rec["single"] == rec["single_again"],
            "eight per prompt": score(by_order(rec["batches"], t.parse_batch)), "eight per prompt with schema": score(by_order(rec["schema"], parse_schema)),
            "unclear message after seven equal ones": {"runs": len(last), "no answer": sum(x is None for _, _, x in last), "label of the neighbours": sum(x == n for n, _, x in last),
                                                       "label as when asked alone": sum(x == alone[m] for _, m, x in last), "another label": sum(x is not None and x != n and x != alone[m] for n, m, x in last)}}


def main():
    for model, rec in load().items():
        print(model)
        for k, v in summary(rec).items():
            if isinstance(v, dict):
                print(f"  {k}")
                for a, b in v.items():
                    print(f"    {a}: {b}")
            else:
                print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
