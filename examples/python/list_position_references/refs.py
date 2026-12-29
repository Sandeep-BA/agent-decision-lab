"""Resolve "the second one" after the list has changed. Author: Sandeep Belgavi.

A person sees a numbered list of cases and answers with a number. Before the answer arrives, the list may change.
Run: python refs.py
"""
import itertools
from dataclasses import dataclass, field

BASE = (("CASE-2001", 1), ("CASE-2002", 1), ("CASE-2003", 1), ("CASE-2004", 1), ("CASE-2005", 1))
CHANGES = ("none", "new_on_top", "first_closed", "picked_closed", "picked_edited", "resorted")
STRATEGIES = ("current_position", "shown_position", "shown_and_checked")


def change(cases, kind, position):
    """The list as it is when the answer arrives. position is the 1-based number the person picked."""
    cases, i = list(cases), position - 1
    if kind == "new_on_top":
        cases.insert(0, ("CASE-2006", 1))
    elif kind == "first_closed":
        cases.pop(0)
    elif kind == "picked_closed":
        cases.pop(i)
    elif kind == "picked_edited":
        cases[i] = (cases[i][0], cases[i][1] + 1)
    elif kind == "resorted":
        cases.reverse()
    elif kind != "none":
        raise ValueError(kind)
    return cases


def resolve(shown, now, position, strategy):
    """Return (action, case id). Actions: act, ask."""
    if strategy == "current_position":
        return ("act", now[position - 1][0]) if position <= len(now) else ("ask", None)
    case, version = shown[position - 1]
    if strategy == "shown_position":
        return ("act", case)
    if strategy != "shown_and_checked":
        raise ValueError(strategy)
    current = dict(now).get(case)
    return ("act", case) if current == version else ("ask", case)


def verdict(shown, now, position, strategy):
    action, case = resolve(shown, now, position, strategy)
    if action == "ask":
        return "asked"
    if case != shown[position - 1][0]:
        return "wrong case"
    return "right" if dict(now).get(case) == shown[position - 1][1] else "right case, changed since"


def table():
    out = {}
    for strategy, kind in itertools.product(STRATEGIES, CHANGES):
        row = out.setdefault(strategy, {}).setdefault(kind, {})
        for position in range(1, len(BASE) + 1):
            v = verdict(BASE, change(BASE, kind, position), position, strategy)
            row[v] = row.get(v, 0) + 1
    return out


@dataclass
class ShownLists:
    """Lists shown in one conversation. Labels such as B2 never repeat and point to an id and a version."""
    labels: dict = field(default_factory=dict)
    shown: int = 0

    def show(self, cases):
        letter = chr(ord("A") + self.shown)
        self.shown += 1
        rows = []
        for n, (case, version) in enumerate(cases, 1):
            self.labels[f"{letter}{n}"] = (case, version)
            rows.append(f"{letter}{n}  {case}")
        return rows

    def pick(self, label, now):
        """now maps case id to version. Unknown labels are refused, changed cases are handed back to the person."""
        if label not in self.labels:
            return {"status": "unknown_label", "known": sorted(self.labels)}
        case, version = self.labels[label]
        if case not in now:
            return {"status": "gone", "case": case}
        if now[case] != version:
            return {"status": "changed", "case": case}
        return {"status": "ok", "case": case, "version": version}


def main():
    for strategy, rows in table().items():
        print(strategy)
        for kind, counts in rows.items():
            print(f"  {kind:14}" + ", ".join(f"{v}: {n}" for v, n in counts.items()))
    lists = ShownLists()
    print(lists.show(BASE[:3]), lists.show(BASE[3:]))
    now = dict(change(BASE, "picked_edited", 5))
    for label in ("A2", "B1", "B2", "2"):
        print(label, lists.pick(label, now))


if __name__ == "__main__":
    main()
