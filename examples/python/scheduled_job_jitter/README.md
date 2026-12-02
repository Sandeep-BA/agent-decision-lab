# Every Instance Runs Its Job at the Top of the Hour: Spread Scheduled Work With Deterministic Jitter

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Every Instance Runs Its Job at the Top of the Hour: Spread Scheduled Work With Deterministic Jitter* (https://aicassindra.com/blogs/distributed/scheduled_jobs_deterministic_jitter.html).

`model.py` is the model behind the interactive lab. A fleet of 400 instances runs the same hourly job against one shared dependency (capacity 50 requests per second); each run sends one request per second for 5 seconds. Start times come from one of four strategies: none (clock skew only), a fresh random offset per run, a fixed FNV-1a hash offset per instance, and slotted offsets. The site's JavaScript port is checked against it preset by preset.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install. No credentials are needed; `.env.example` lists the only optional setting, if any.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`, worst peak per second / seconds over capacity: no jitter 400 / 30 (54 with 5 s of clock skew); random offset per run 16 / 0, with a different peak each hour; hash offset 12 / 0, the same every hour; slotted 7 / 0, equal to the even-spread bound. A 30-second window still peaks at 78 (162 seconds over), and 60-second runs exceed capacity under any spread because even spreading gives 67.

## Limitations

Whole seconds, identical runs, a fixed capacity and no retries or queueing at the dependency. Real schedulers hash different inputs (systemd FixedRandomDelay, Jenkins H), so offsets differ from FNV-1a. All data is synthetic. Views are my own and do not represent any employer, past or present.
