"""Undo an agent edit after a person has edited the same record. Author: Sandeep Belgavi.

One case record, one agent edit, up to four later edits by people, six undo strategies. Every result is
compared with the reference: the same later edits replayed on the record as if the agent had not touched it.
"""
import itertools
import json
import sys

BEFORE = {"amount": 20, "priority": "normal", "labels": ["refund"], "owner": "Geetha"}
AGENT = {"amount": ("add", 10), "priority": ("set", "high"), "labels": ("label", "damaged")}
LATER = {
    "amount": {"none": None, "add5": ("add", 5), "set50": ("set", 50)},
    "priority": {"none": None, "urgent": ("set", "urgent"), "confirm": ("set", "high")},
    "labels": {"none": None, "remove": ("unlabel", "damaged"), "gift": ("label", "gift")},
    "owner": {"none": None, "jenya": ("set", "Jenya")},
}
STRATEGIES = ("restore_record", "restore_fields", "inverse", "value_check", "version_check", "replay")
FIELDS = ("amount", "priority", "labels", "owner")


def apply(value, op):
    if op is None:
        return value
    kind, x = op
    if kind == "add":
        return value + x
    if kind == "set":
        return x
    if kind == "label":
        return sorted(set(value) | {x})
    return [v for v in value if v != x]


def undo(strategy, before, after, current, later):
    """Return (record after the undo, fields handed to a person)."""
    result, ask = dict(current), []
    if strategy == "restore_record":
        return dict(before), ask
    for f in AGENT:
        if strategy == "restore_fields":
            result[f] = before[f]
        elif strategy == "inverse":
            kind, x = AGENT[f]
            result[f] = current[f] - x if kind == "add" else before[f] if kind == "set" else [v for v in current[f] if v != x]
        elif strategy == "value_check":
            if current[f] == after[f]:
                result[f] = before[f]
            else:
                ask.append(f)
        elif strategy == "version_check":
            if later[f] is None:
                result[f] = before[f]
            else:
                ask.append(f)
        else:
            result[f] = apply(before[f], later[f])
    return result, ask


def run(amount="none", priority="none", labels="none", owner="none", strategy="restore_record"):
    choice = {"amount": amount, "priority": priority, "labels": labels, "owner": owner}
    if strategy not in STRATEGIES:
        raise ValueError("strategy")
    later = {}
    for f, name in choice.items():
        if name not in LATER[f]:
            raise ValueError(f)
        later[f] = LATER[f][name]
    after = {f: apply(BEFORE[f], AGENT.get(f)) for f in FIELDS}
    current = {f: apply(after[f], later[f]) for f in FIELDS}
    reference = {f: apply(BEFORE[f], later[f]) for f in FIELDS}
    final, ask = undo(strategy, BEFORE, after, current, later)
    verdict = {f: "asked" if f in ask else "right" if final[f] == reference[f] else "wrong" for f in FIELDS}
    return {"after": after, "current": current, "reference": reference, "final": final, "verdict": verdict,
            "wrong": sum(v == "wrong" for v in verdict.values()), "asked": len(ask)}


def settings():
    for a, p, l, o in itertools.product(*(LATER[f] for f in FIELDS)):
        for s in STRATEGIES:
            yield {"amount": a, "priority": p, "labels": l, "owner": o, "strategy": s}


def summary():
    out = {}
    for s in STRATEGIES:
        rows = [run(**x) for x in settings() if x["strategy"] == s]
        out[s] = {"settings": len(rows), "with a wrong field": sum(r["wrong"] > 0 for r in rows), "wrong fields": sum(r["wrong"] for r in rows),
                  "questions": sum(r["asked"] for r in rows)}
    return out


if __name__ == "__main__":
    if "--vectors" in sys.argv:
        vec = []
        for x in settings():
            r = run(**x)
            vec.append([x, [r["final"][f] for f in FIELDS], [r["verdict"][f] for f in FIELDS]])
        print(json.dumps(vec, separators=(",", ":")))
    else:
        for name, row in summary().items():
            print(f"{name:15}", row)
        print("untouched since", run(strategy="value_check")["final"])
        print("confirm, value check", run(priority="confirm", strategy="value_check")["verdict"])
        print("confirm, version check", run(priority="confirm", strategy="version_check")["verdict"])
        print("amount +5, inverse", run(amount="add5", strategy="inverse")["final"]["amount"], "; amount set 50, inverse", run(amount="set50", strategy="inverse")["final"]["amount"])
