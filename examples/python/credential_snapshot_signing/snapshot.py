"""Torn reads of a refreshable three-part credential, and the frozen-snapshot fix, without AWS.

Author: Sandeep Belgavi. `RefreshingCredential` mimics the pattern of botocore's RefreshableCredentials:
each property read may refresh when the credential is inside its refresh window. Signing reads three
properties, so a refresh between reads mixes values from different renewals. `frozen()` returns all
three from one renewal under a lock.
"""
from __future__ import annotations

import hashlib
import hmac
import threading
from typing import NamedTuple


class Frozen(NamedTuple):
    access_key: str
    secret_key: str
    token: str


class RefreshingCredential:
    def __init__(self, lifetime: float, refresh_window: float, clock):
        self.lifetime, self.window, self.clock = lifetime, refresh_window, clock
        self.renewals = 0
        self._lock = threading.Lock()
        self._renew()

    def _renew(self):
        self.renewals += 1
        n = self.renewals
        self._values = Frozen(f"example-access-key-{n}", f"example-secret-key-{n}", f"example-session-token-{n}")
        self._expires = self.clock() + self.lifetime

    def _maybe_refresh(self):
        if self._expires - self.clock() < self.window:
            with self._lock:
                if self._expires - self.clock() < self.window:
                    self._renew()

    @property
    def access_key(self):
        self._maybe_refresh(); return self._values.access_key

    @property
    def secret_key(self):
        self._maybe_refresh(); return self._values.secret_key

    @property
    def token(self):
        self._maybe_refresh(); return self._values.token

    def frozen(self) -> Frozen:
        self._maybe_refresh()
        with self._lock:
            return self._values


def sign(creds, payload: bytes) -> dict:
    """A stand-in for request signing: reads the three parts once each, in the order SigV4 needs them."""
    key_id = creds.access_key
    mac = hmac.new(creds.secret_key.encode(), payload, hashlib.sha256).hexdigest()
    return {"key_id": key_id, "mac": mac, "token": creds.token}


def verify(sig: dict, payload: bytes, issued: dict[str, Frozen]) -> bool:
    """The server looks up the secret by key id and checks the token belongs to the same renewal."""
    f = issued.get(sig["key_id"])
    if f is None or f.token != sig["token"]:
        return False
    return hmac.compare_digest(hmac.new(f.secret_key.encode(), payload, hashlib.sha256).hexdigest(), sig["mac"])


def demo(lifetime: float, window: float, use_frozen: bool) -> dict:
    t = [0.0]
    creds = RefreshingCredential(lifetime, window, clock=lambda: t[0])
    issued = {}
    original = creds._renew

    def renew_and_record():
        original(); issued[creds._values.access_key] = creds._values
    creds._renew = renew_and_record
    issued[creds._values.access_key] = creds._values
    before = creds.renewals
    sig = sign(creds.frozen() if use_frozen else creds, b'{"case":"CASE-5521"}')
    return {"lifetime_s": lifetime, "frozen": use_frozen, "renewals_while_signing": creds.renewals - before,
            "key_id": sig["key_id"], "token": sig["token"], "accepted": verify(sig, b'{"case":"CASE-5521"}', issued)}


if __name__ == "__main__":
    import json
    print(json.dumps([demo(3600, 900, False), demo(840, 900, False), demo(840, 900, True)], indent=2))
