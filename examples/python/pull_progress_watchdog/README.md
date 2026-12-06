# containerd 2.4.3 Stops Cancelling Image Pulls That Are Still Unpacking

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/distributed/containerd_2_4_3_pull_progress_watchdog.html

A Python model of the CRI transfer progress reporter and the 300 ms transfer tracker, written from the containerd 2.4.2 and 2.4.3 source. It replays a synthetic three-layer pull and shows when a skipped `complete` event leaks the active request counter and the no-progress watchdog cancels a working unpack. It mirrors the interactive lab on the site.

## Prerequisites

Python 3.11 or later. Standard library only. containerd is not run.

## Commands

```text
python demo.py
python -m unittest discover -v
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

Default (2.4.2 handler, 50 ms gap, 300 ms polls, 300 s timeout): two layers miss their completion event, the last new bytes arrive at 60 s and the watchdog cancels at 370 s, before the pull would finish at 402.15 s. With the 2.4.3 handler the pull completes. With a 400 ms gap, or a 0 timeout, 2.4.2 also completes (the second with a leaked counter). Recorded on December 6, 2026.

## Limitations

Source-derived model with fixed synthetic timings; it was not validated against a running containerd. Registry behaviour, concurrent pulls and the local pull path are not modelled.

Views are my own and do not represent any employer, past or present.
