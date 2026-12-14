"""Model of certificate-bound tokens, two caches and recovery after HTTP 401.

Author: Sandeep Belgavi. Companion to "ADK Python 2.16.1 Reloads the Client Certificate
and the Token After a 401" on aicassindra.com.

A tool calls an API every 70 seconds. The API accepts a call only when the bearer token
is bound to the client certificate presented on the TLS connection. The client keeps:

- a token cache: a token lives 3600 s and is reused until 300 s before expiry;
- a client-certificate cache: a loaded certificate is reused for 300 s.

The workload certificate rotates at a chosen second. Recovery policies after a 401:

- none: report the error; caches refresh on their own schedules.
- token_only: evict the token, exchange again, retry once.
- token_and_cert: evict the token and the certificate cache, exchange, retry once
  (the shape of ADK Python 2.16.1 for service-account credentials on googleapis.com).

Also modelled: one recovery per credential at a time (a claim), and a generation
counter that stops a slow exchange started before an eviction from writing its stale
token back. Synthetic and deterministic; no network, no Google libraries.
"""
from __future__ import annotations

from dataclasses import dataclass, field

TOKEN_LIFETIME = 3600
TOKEN_EARLY_REFRESH = 300
CERT_CACHE_SECONDS = 300


@dataclass
class World:
    rotate_at: int
    token: tuple[str, int] | None = None  # (bound certificate, expires_at)
    cert: tuple[str, int] | None = None   # (certificate, loaded_at)
    exchanges: int = 0
    cert_loads: int = 0

    def current_cert(self, now: int) -> str:
        return "cert-2" if now >= self.rotate_at else "cert-1"

    def get_cert(self, now: int) -> str:
        if self.cert is None or now - self.cert[1] >= CERT_CACHE_SECONDS:
            self.cert = (self.current_cert(now), now)
            self.cert_loads += 1
        return self.cert[0]

    def get_token(self, now: int) -> tuple[str, int]:
        if self.token is None or now >= self.token[1] - TOKEN_EARLY_REFRESH:
            # The token service binds the token to the certificate the workload holds now.
            self.token = (self.current_cert(now), now + TOKEN_LIFETIME)
            self.exchanges += 1
        return self.token


def call(world: World, now: int) -> bool:
    presented = world.get_cert(now)
    bound, _ = world.get_token(now)
    return presented == bound


def simulate(policy: str, rotate_at: int, end: int = 7210, every: int = 70) -> dict:
    assert policy in ("none", "token_only", "token_and_cert"), policy
    w = World(rotate_at=rotate_at)
    failed, recovered, first_fail = 0, 0, None
    for now in range(0, end + 1, every):
        if call(w, now):
            continue
        if policy != "none":
            w.token = None  # evict; the next get_token exchanges again
            if policy == "token_and_cert":
                w.cert = None  # drop the cached certificate so the retry reloads it
            if call(w, now):  # one retry, the recovery budget
                recovered += 1
                continue
        failed += 1
        first_fail = now if first_fail is None else first_fail
    return {"policy": policy, "rotate_at": rotate_at, "calls": end // every + 1, "failed": failed,
            "recovered_by_retry": recovered, "first_failure_s": first_fail,
            "token_exchanges": w.exchanges, "cert_loads": w.cert_loads}


def concurrent_401s(callers: int, claim: bool) -> dict:
    """Several tool calls see a 401 in the same tick. Without a claim every caller exchanges."""
    exchanges, retried, told_to_retry_later = 0, 0, 0
    claimed = False
    for _ in range(callers):
        if claim and claimed:
            told_to_retry_later += 1  # reports the ordinary retryable API error
            continue
        claimed = True
        exchanges += 1
        retried += 1
    return {"callers": callers, "claim": claim, "token_exchanges": exchanges,
            "immediate_retries": retried, "reported_retryable": told_to_retry_later}


@dataclass
class TokenCache:
    use_generation: bool
    value: str | None = None
    generation: int = 0
    log: list[str] = field(default_factory=list)

    def begin_exchange(self) -> int:
        return self.generation

    def finish_exchange(self, started_generation: int, token: str) -> None:
        if self.use_generation and started_generation != self.generation:
            self.log.append(f"dropped stale write of {token}")
            return
        self.value = token
        self.log.append(f"stored {token}")

    def evict(self) -> None:
        self.generation += 1
        self.value = None
        self.log.append("evicted")


def stale_writeback(use_generation: bool) -> dict:
    """A slow exchange starts before a 401 eviction and finishes after a fresh exchange."""
    cache = TokenCache(use_generation)
    slow = cache.begin_exchange()      # call A starts exchanging with the old certificate
    cache.evict()                      # call B gets a 401 and evicts
    fresh = cache.begin_exchange()
    cache.finish_exchange(fresh, "token bound to cert-2")
    cache.finish_exchange(slow, "token bound to cert-1")  # A finishes late
    return {"use_generation": use_generation, "cached": cache.value, "log": cache.log}


def main() -> None:
    import json
    for rotate_at in (1000, 3200):
        for policy in ("none", "token_only", "token_and_cert"):
            print(json.dumps(simulate(policy, rotate_at)))
    for claim in (False, True):
        print(json.dumps(concurrent_401s(5, claim)))
    for g in (False, True):
        print(json.dumps(stale_writeback(g)))


if __name__ == "__main__":
    main()
