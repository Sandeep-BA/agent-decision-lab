# Protect a Training Run on a Shared GPU: Refuse Competing Requests at Once and Keep the Lease Across Restarts

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Protect a Training Run on a Shared GPU: Refuse Competing Requests at Once and Keep the Lease Across Restarts* (https://aicassindra.com/blogs/gpu/gpu_training_lease_refusal_restart.html).

`model.py` is a seeded admission model for one shared GPU while a training run holds it: refuse competing requests at once (a training lock), let them wait until the training ends or their deadline (pinned), or drain the training (no protection), plus three rules for a scheduler restart. The interactive lab on aicassindra.com runs the same model in the browser.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install for `example.py` and the tests.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json` (seed 15, 40 requests plus 3 restart retries): the lock serves 5 after the training and refuses 38 at once; pinned times out 35 after 2,100 s of waiting; no protection serves 40, interrupts the training 19 times, loses 69 minutes and finishes at minute 266.7; a fixed 15 s restart grace admits 1 request onto the training card and no grace admits 3.

## Limitations

A simulation of admission rules following the Berth 0.6.0 release notes, not Berth code and not a GPU measurement. No VRAM accounting or unmanaged processes. All data is synthetic. Views are my own and do not represent any employer, past or present.
