"""Projected ServiceAccount token rotation with a fake clock. Author: Sandeep Belgavi.

A simulated kubelet writes a token file and replaces it at 80 percent of its lifetime, using a
write-then-rename so readers see either the old or the new token, never half. A simulated API
server accepts a token until its expiry. Tokens are synthetic labels, not JWTs.
"""
from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path


class FakeClock:
    def __init__(self, now: float = 0.0):
        self.now = now

    def __call__(self) -> float:
        return self.now


class Kubelet:
    """Requests a new token when the current one is older than 80% of its lifetime (or 24 h)."""

    def __init__(self, path: Path, ttl: int, clock: FakeClock, sync_delay: int = 0):
        self.path, self.ttl, self.clock, self.sync_delay = path, ttl, clock, sync_delay
        self.serial, self.issued, self.pending_at = 0, None, None
        self._issue()

    def _issue(self) -> None:
        self.serial += 1
        self.issued = self.clock()
        self.pending_at = self.clock() + (self.sync_delay if self.serial > 1 else 0)
        self.pending = f"token-{self.serial}-exp-{int(self.issued + self.ttl)}"
        if self.serial == 1:
            self._write()

    def _write(self) -> None:
        tmp = self.path.with_name(".token.tmp")
        tmp.write_text(self.pending, encoding="ascii")
        os.replace(tmp, self.path)  # atomic swap, like the ..data link rename
        self.pending_at = None

    def tick(self) -> None:
        now = self.clock()
        if self.pending_at is not None and now >= self.pending_at:
            self._write()
        age = now - self.issued
        if self.pending_at is None and (age >= 0.8 * self.ttl or age >= 86400):
            self._issue()
            if self.pending_at <= now:
                self._write()


def api_accepts(token: str, now: float) -> bool:
    return now < int(token.rsplit("-", 1)[1])


@dataclass
class Response:
    status: int


class ProjectedToken:
    """Returns the current token; re-reads the file at most every max_age seconds."""

    def __init__(self, path: str, max_age: float = 60.0, clock=None):
        self.path, self.max_age, self.clock = Path(path), max_age, clock
        self.value, self.read_at = None, float("-inf")

    def get(self, force: bool = False) -> str:
        if force or self.clock() - self.read_at >= self.max_age:
            self.value = self.path.read_text(encoding="ascii").strip()
            self.read_at = self.clock()
        return self.value


class StartupCachedToken:
    def __init__(self, path: str):
        self.value = Path(path).read_text(encoding="ascii").strip()

    def get(self, force: bool = False) -> str:
        return self.value


def call_with_token(token, send) -> Response:
    response = send(token.get())
    if response.status == 401:
        response = send(token.get(force=True))  # the kubelet may have rotated it
    return response


def simulate(ttl: int, client: str, max_age: int = 300, start: int = 0, duration: int = 3 * 3600,
             every: int = 10, retry: bool = False, sync_delay: int = 0) -> dict:
    """Run requests every `every` seconds from `start` to `duration`; count 401 responses seen by the caller."""
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "token"
        clock = FakeClock(0)
        kubelet = Kubelet(path, ttl, clock, sync_delay)
        token = None
        failures, first_failure, requests = 0, None, 0
        for t in range(0, duration, every):
            clock.now = t
            kubelet.tick()
            if t < start:
                continue
            if token is None:
                token = StartupCachedToken(str(path)) if client == "startup" else ProjectedToken(str(path), max_age, clock)
            send = lambda tok: Response(200 if api_accepts(tok, clock()) else 401)
            r = call_with_token(token, send) if retry else send(token.get())
            requests += 1
            if r.status == 401:
                failures += 1
                first_failure = t if first_failure is None else first_failure
        return {"ttl": ttl, "client": client, "max_age": max_age, "start": start, "retry": retry,
                "requests": requests, "unauthorized": failures, "first_unauthorized_at": first_failure,
                "tokens_issued": kubelet.serial}


def worst_phase(ttl: int, max_age: int, retry: bool = False) -> dict:
    """Try every client start phase within one re-read interval and return the worst."""
    runs = [simulate(ttl, "reread", max_age, start=s, duration=3 * ttl + max_age, retry=retry)
            for s in range(0, max_age + ttl, 30)]
    return max(runs, key=lambda r: r["unauthorized"])


def demo() -> dict:
    return {
        "startup_cached_1h": simulate(3600, "startup"),
        "reread_5min_1h_worst": worst_phase(3600, 300),
        "reread_5min_10min_worst": worst_phase(600, 300),
        "reread_5min_10min_retry_worst": worst_phase(600, 300, retry=True),
        "reread_1min_10min_worst": worst_phase(600, 60),
    }


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
