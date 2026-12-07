# Measure Timeouts With a Monotonic Clock: What a Wall-Clock Step Does to Deadlines

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/distributed/monotonic_clock_timeouts.html

Two timeout helpers, one using the wall clock and one a monotonic clock, with the clock and sleep injected so a fake wall clock can be stepped. It replays the six calls from the article and computes the budget a downstream service sees under remaining-duration and absolute-deadline propagation.

## Prerequisites

Python 3.11 or later. Standard library only; `requirements.txt` is empty on purpose.

## Commands

```text
python demo.py
python -m unittest discover -v
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

All data is synthetic (Belgavi's Book Store help-desk cases and services). Wall clock stepped forward 60 s at 20 s: CASE-8102 and CASE-8104 cancelled at 20 s (CASE-8104 falsely), 35 s of downstream work after cancellation. Stepped back 60 s: CASE-8102 finishes at 45 s, 11 s past its budget. Monotonic: only CASE-8102 (34 s) and CASE-8106 (60 s) time out, for any step. Downstream budget: 29.5 s remaining-duration, -15.5 s absolute with the downstream 45 s ahead, 49.5 s with it 20 s behind (14 s of overrun). `recorded-output.json` is the output of `python demo.py` on December 7, 2026.

## Limitations

Fake clocks with a 0.25 s tick, one step, constant transit time. Real clocks also slew, and real services may ignore deadlines.

Views are my own and do not represent any employer, past or present.
