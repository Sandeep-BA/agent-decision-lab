"""Which events a compactor selects, with and without isolation scopes. Author: Sandeep Belgavi.

A model of the selection rules that google/adk-java commit 012c1f8 (shipped in ADK Java 2.0.0) added:
- token-threshold compaction works on the events of one isolation scope, or on unscoped events;
- inside a scope it reads only prompt token counts reported by the scope's own agent;
- sliding-window compaction considers only unscoped events.
It does not call ADK or a model. Earlier summaries and token estimates are left out.
"""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass


@dataclass(frozen=True)
class Ev:
    author: str
    scope: str | None = None
    prompt_tokens: int | None = None


def bookstore_session() -> list[Ev]:
    """18 synthetic events: a help desk delegates a refund check to a task agent in scope call-7."""
    ev = [Ev("user"), Ev("desk", None, 1800)]
    for i in range(6):
        ev += [Ev("refund_check", "call-7", 2500 + 1500 * i), Ev("tool", "call-7")]
    ev += [Ev("lookup", "call-7", 1200), Ev("desk", None, 2600), Ev("user"), Ev("desk", None, 3100)]
    return ev


def latest_prompt_tokens(events: list[Ev], agent: str | None) -> int:
    for e in reversed(events):
        if e.prompt_tokens is not None and (agent is None or e.author == agent):
            return e.prompt_tokens
    return 0


def to_compact(events: list[Ev], scope: str | None, agent: str | None, threshold: int, retain: int,
               scoped: bool = True) -> tuple[int, list[int]]:
    """Return (token count used, indexes of events that would be summarized)."""
    idx = [i for i, e in enumerate(events) if not scoped or e.scope == scope]
    mine = [events[i] for i in idx]
    # A scope counts only its agent's tokens; agent=None reads whichever count came last.
    count = latest_prompt_tokens(mine, agent if scoped else None)
    if count < threshold:
        return count, []
    return count, idx[:-retain] if retain else idx


def sliding_window_eligible(events: list[Ev], scoped: bool = True) -> list[int]:
    return [i for i, e in enumerate(events) if not scoped or e.scope is None]


def report(threshold: int = 8000, retain: int = 2) -> dict:
    ev = bookstore_session()
    rows = {}
    for name, kw in {"one_history_old_rules": dict(scope=None, agent=None, scoped=False),
                     "unscoped_new_rules": dict(scope=None, agent=None),
                     "call7_refund_check_only": dict(scope="call-7", agent="refund_check"),
                     "call7_any_author": dict(scope="call-7", agent=None)}.items():
        count, sel = to_compact(ev, threshold=threshold, retain=retain, **kw)
        rows[name] = {"count_used": count, "compacted": len(sel), "scoped_in_selection": sum(1 for i in sel if ev[i].scope)}
    rows["sliding_window"] = {"eligible_old_rules": len(sliding_window_eligible(ev, False)),
                              "eligible_new_rules": len(sliding_window_eligible(ev, True))}
    return {"events": len(ev), "scoped_events": sum(1 for e in ev if e.scope), "threshold": threshold, "retain": retain, "rows": rows}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--threshold", type=int, default=8000)
    ap.add_argument("--retain", type=int, default=2)
    a = ap.parse_args()
    print(json.dumps(report(a.threshold, a.retain), indent=1))


if __name__ == "__main__":
    main()
