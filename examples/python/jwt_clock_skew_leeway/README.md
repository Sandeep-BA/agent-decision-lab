# Clock Skew Rejects Fresh Tokens: iat and nbf Checks, Leeway Size and What Leeway Extends

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/security/jwt_clock_skew_leeway.html.

`example.py` restates PyJWT 2.15.1's time checks as a model (`model`), computes the acceptance window that leeway creates and sizes leeway from observed clock offsets. `pyjwt_decode` and `probe.py` mint HS256 tokens with a chosen issuer skew and decode them with the real library; `measured-pyjwt-2.15.1.jsonl` is a recorded probe.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). Install `pyjwt==2.15.1` for the live test and the probe; the model runs without it.

## Commands

From this directory:

```text
pip install -r requirements.txt
python -m unittest -v test_example.py
python probe.py
```

## Expected output

An issuer 2 seconds fast fails without leeway (future `iat`), 60 seconds of leeway accepts skews up to 60 seconds and extends a 300-second token to 360 seconds, and offsets of 0.4, -1.8, 2.6 and -0.2 seconds give a leeway of 7. The live test compares the model with PyJWT for 16 cases.

## Limitations

HS256 with a fixed local test key that is not a secret. Other JWT libraries treat `iat` differently; the model describes PyJWT 2.15.1 only. All data is synthetic. Views are my own and do not represent any employer, past or present.
