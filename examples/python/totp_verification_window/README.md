# totp_verification_window

**Author: Sandeep Belgavi**

Companion to the guide *TOTP Verification: Time-Step Window, Clock Drift and Replayed Codes* on aicassindra.com
(https://aicassindra.com/blogs/security/totp_verification_window_replay.html).

`totp.py` implements RFC 6238 TOTP on the standard library and a verifier with two settings: how many 30-second steps either side of now are accepted, and whether the last accepted step is stored so the same code cannot log in twice. Without that store, one code keeps verifying for up to (2w+1)x30 seconds. The tests check the generator against the RFC 6238 Appendix B vectors and, if pyotp is installed, show that `pyotp.TOTP.verify` agrees on codes and keeps no replay state.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: totp.py, test_totp.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer. pyotp 2.12.5 is optional and only used by one cross-check test.

## Run

```
python totp.py
python -m unittest -v
pip install -r requirements.txt
python -m unittest -v
```

## Expected output

See `expected_output.txt`: for windows 0, 1 and 2, the same code tried at eight moments, with and without the replay guard, then the skew cases.

## Tests

Seven tests: RFC 6238 SHA-1 vectors, repeated acceptance without the guard, refusal of a replay and of an older step, skew tolerance, the acceptance-time formula, and the pyotp comparison.

## Limitations

- SHA-1, 6 digits, 30-second period only in the demo; the RFC SHA-256 and SHA-512 vectors are not included.
- The last-used step lives in memory. In a service it must be stored per user and updated in the same transaction that accepts the login.
- No rate limiting or lockout; brute force against a 6-digit code is a separate control.
