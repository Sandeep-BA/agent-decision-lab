"""TOTP (RFC 6238) verification with an explicit window and a last-used-step replay guard.

Author: Sandeep Belgavi. Companion to *TOTP Verification: Time-Step Window, Clock Drift and Replayed Codes*.
Standard library only. Secrets here are synthetic test values, never real accounts.
"""
import hashlib
import hmac
import struct
from dataclasses import dataclass, field


def hotp(key: bytes, counter: int, digits: int = 6, digest=hashlib.sha1) -> str:
    """RFC 4226 HOTP with dynamic truncation."""
    mac = hmac.new(key, struct.pack('>Q', counter), digest).digest()
    off = mac[-1] & 0x0F
    code = (struct.unpack('>I', mac[off:off + 4])[0] & 0x7FFFFFFF) % (10 ** digits)
    return str(code).zfill(digits)


def step_of(unix_time: int, period: int = 30, t0: int = 0) -> int:
    return (unix_time - t0) // period


def totp(key: bytes, unix_time: int, digits: int = 6, period: int = 30, digest=hashlib.sha1) -> str:
    return hotp(key, step_of(unix_time, period), digits, digest)


@dataclass
class Verifier:
    """Accepts a code if it matches a step in [now - window, now + window] and that step is newer than the last one used.

    `last_step` must be stored per user in the same transaction that accepts the login; with replay_guard off,
    the same code verifies again and again for as long as its step stays inside the window.
    """
    key: bytes
    window: int = 1
    period: int = 30
    digits: int = 6
    replay_guard: bool = True
    last_step: int = -1
    log: list = field(default_factory=list)

    def verify(self, code: str, unix_time: int) -> tuple:
        now = step_of(unix_time, self.period)
        for s in range(now - self.window, now + self.window + 1):
            if hmac.compare_digest(hotp(self.key, s, self.digits), code):
                if self.replay_guard and s <= self.last_step:
                    self.log.append((unix_time, code, 'refused_replay', s - now))
                    return False, 'refused_replay', s - now
                self.last_step = max(self.last_step, s)
                self.log.append((unix_time, code, 'accepted', s - now))
                return True, 'accepted', s - now
        self.log.append((unix_time, code, 'refused_no_match', None))
        return False, 'refused_no_match', None


def acceptance_seconds(window: int, period: int = 30) -> int:
    """How long one code keeps verifying, at most, if nothing stores the used step."""
    return (2 * window + 1) * period


if __name__ == '__main__':
    key = '-'.join(['belgavi', 'book', 'store', 'demo']).encode()  # synthetic
    t = 1_798_200_000  # a fixed instant; codes below depend only on it
    code = totp(key, t)
    print('code at t:', code, 'step', step_of(t))
    for window in (0, 1, 2):
        for guard in (False, True):
            v = Verifier(key, window=window, replay_guard=guard)
            results = [v.verify(code, t + dt)[1] for dt in (0, 5, 29, 31, 59, 61, 89, 95)]
            print(f'window={window} replay_guard={str(guard):5} ->', ' '.join(results))
    v = Verifier(key, window=1)
    print('clock skew +40s, window 1:', v.verify(totp(key, t + 40), t)[1:])
    v = Verifier(key, window=1)
    print('clock skew +70s, window 1:', v.verify(totp(key, t + 70), t)[1:])
    print('max acceptance with no guard: window 0 ->', acceptance_seconds(0), 's; window 1 ->', acceptance_seconds(1), 's; window 2 ->', acceptance_seconds(2), 's')
