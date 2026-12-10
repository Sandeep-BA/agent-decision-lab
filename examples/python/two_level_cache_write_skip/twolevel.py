"""A two-level cache client that skips identical writes, with the two fixes: refresh after half the expiration,
and a marker key that detects data loss in the external tier.

Author: Sandeep Belgavi. The external tier is an in-memory fake with expiry; time is passed in explicitly.
The design follows the behaviour described in Argo CD pull requests 31376 and 30303; this is not Argo CD code.
"""
from __future__ import annotations

import uuid


class FakeExternal:
    """A Redis-like store with per-key expiry and a flush() that loses everything."""

    def __init__(self):
        self.data: dict[str, tuple[object, float]] = {}
        self.writes = 0
        self.reads = 0

    def set(self, key, value, now, ttl):
        self.data[key] = (value, now + ttl)
        self.writes += 1

    def get(self, key, now):
        self.reads += 1
        item = self.data.get(key)
        if item is None or now >= item[1]:
            self.data.pop(key, None)
            return None
        return item[0]

    def flush(self):
        self.data.clear()


class TwoLevelClient:
    def __init__(self, external: FakeExternal, ttl: float, policy: str = "skip_always",
                 marker: bool = False, marker_interval: float = 30.0):
        assert policy in ("skip_always", "skip_half_life", "always_write")
        self.ext, self.ttl, self.policy = external, ttl, policy
        self.marker, self.marker_interval = marker, marker_interval
        self.marker_key = "twolevelclient|marker|" + uuid.uuid4().hex
        self.memory: dict[str, tuple[object, float]] = {}   # key -> (value, stamped_at)
        self.last_marker_check = float("-inf")
        self.skipped = 0
        self.memory_flushes = 0

    def _fresh(self, key, now):
        item = self.memory.get(key)
        if item is None or now >= item[1] + self.ttl:
            self.memory.pop(key, None)
            return None
        return item

    def _write(self, key, value, now):
        self.ext.set(key, value, now, self.ttl)
        if self.marker:
            self.ext.set(self.marker_key, "1", now, 24 * 3600)
        self.memory[key] = (value, now)

    def set(self, key, value, now) -> str:
        item = self._fresh(key, now)
        if item is None or item[0] != value or self.policy == "always_write":
            self._write(key, value, now)
            return "write"
        if self.marker and now - self.last_marker_check >= self.marker_interval:
            self.last_marker_check = now
            if self.ext.get(self.marker_key, now) is None:
                self.memory.clear()
                self.memory_flushes += 1
                self._write(key, value, now)
                return "write_after_data_loss"
        if self.policy == "skip_half_life" and now - item[1] >= self.ttl / 2:
            self._write(key, value, now)
            return "write_refresh"
        self.skipped += 1
        return "skip"

    def get(self, key, now):
        item = self._fresh(key, now)
        if item is not None:
            return item[0]
        return self.ext.get(key, now)


def simulate(policy="skip_always", marker=False, ttl=3600, reconcile=180, flush_at=2400, read_every=60,
             horizon=9000):
    ext = FakeExternal()
    client = TwoLevelClient(ext, ttl, policy, marker)
    if marker:
        ext.set(client.marker_key, "1", 0, 24 * 3600)
    key, value = "app|managed-resources|returns-desk", "resources-v1"
    cold = misses = 0
    flushed = False
    times = sorted({*range(0, horizon + 1, reconcile), *range(0, horizon + 1, read_every), *([flush_at] if flush_at else [])})
    for t in times:
        if flush_at and t == flush_at and not flushed:
            ext.flush(); flushed = True
        if t % reconcile == 0:
            if t > 0 and client._fresh(key, t) is None and ext.get(key, t) is None:
                cold += 1
            client.set(key, value, t)
        if t % read_every == 0 and t > 0 and ext.get(key, t) is None:
            misses += 1
    return {"policy": policy, "marker": marker, "cold_reconciles": cold, "missed_reads": misses,
            "skipped_writes": client.skipped, "memory_flushes": client.memory_flushes}


if __name__ == "__main__":
    import json
    rows = [simulate(p, m) for p in ("skip_always", "skip_half_life", "always_write") for m in (False, True)]
    rows.append(simulate("skip_always", False, flush_at=0))
    rows.append(simulate("skip_half_life", False, flush_at=0))
    print(json.dumps(rows, indent=2))
