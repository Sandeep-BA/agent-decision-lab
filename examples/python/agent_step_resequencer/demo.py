"""Replay synthetic arrival orders through the resequencer. Author: Sandeep Belgavi."""
import json
from resequencer import Resequencer

PATTERNS = {
    "late3": [1, 2, 4, 5, 6, 3, 7, 8],
    "lost3": [1, 2, 4, 5, 6, 7, 8],
    "after_timeout": [1, 2, 4, 5, 6, 7, 8, 3],
    "duplicate": [1, 2, 2, 3, 5, 4, 6],
}


def replay(pattern, capacity=5, gap_timeout=4, late_policy="reject", extra_ticks=10):
    r = Resequencer(capacity, gap_timeout, late_policy)
    log = []
    tick = 0
    for seq in PATTERNS[pattern]:
        tick += 1
        for kind, s, _ in r.offer(seq, f"CASE-4107 step {seq}", tick):
            log.append({"tick": tick, "decision": kind, "step": s})
    for _ in range(extra_ticks):
        if not r.heap:
            break
        tick += 1
        for kind, s, _ in r.expire(tick):
            log.append({"tick": tick, "decision": kind, "step": s})
    return log


if __name__ == "__main__":
    print(json.dumps({"default": replay("late3"), "timeout_2": replay("late3", gap_timeout=2), "lost": replay("lost3")}, indent=1))
