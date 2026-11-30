# A Burst of Agent Sessions Can Leave a Prefix Cache Missing Every Turn: Why a Session Cap Restores Reuse

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Burst of Agent Sessions Can Leave a Prefix Cache Missing Every Turn: Why a Session Cap Restores Reuse* (https://aicassindra.com/blogs/llm/prefix_cache_trap_session_cap.html).

`model.py` is a seeded discrete-event model of agent sessions on one prefill server with an LRU prefix cache over whole sessions, an optional burst and an optional client-side session cap (from the start or engaged later). The interactive lab on aicassindra.com runs the same model in the browser.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: at 0.5 sessions per second the model stays at about 0.997 follow-up hits without a burst; a 200-session burst at 900 s leaves every later window at 0 hits with 1,339 sessions in the system; a cap of 40 from the start keeps hits near 0.99 at a mean client wait of 46 s; a cap of 40 engaged at 1,800 s restores 0.97 by the end, while a cap of 50 does not; at 0.4 sessions per second a burst of 10 is absorbed and a burst of 20 traps.

## Limitations

A toy model of the feedback loop in arXiv 2611.08902, not its engines, GPUs or numbers: one server, no batching, LRU over whole sessions, equal sessions. All data is synthetic. Views are my own and do not represent any employer, past or present.
