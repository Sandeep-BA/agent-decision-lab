# langgraph_stream_waiter

**Author: Sandeep Belgavi**

Companion to the guide *LangGraph 1.3.0: A Stream Waiter Took a max_concurrency Worker and Sync stream() Hung* on aicassindra.com
(https://aicassindra.com/blogs/agents/langgraph_1_3_stream_waiter_max_concurrency.html).

LangGraph 1.3.0 fixed a hang: sync `stream()` with `max_concurrency=1` and a concurrent stream mode such as `custom` submitted its blocking output waiter to the same thread pool that runs the graph's tasks. `waiter_pool.py` reproduces the mechanism from scratch with `ThreadPoolExecutor` and shows the fix, a `Future` that `put()` resolves. `langgraph_probe.py` runs a one-node graph on both LangGraph versions without any model call.

Files: `waiter_pool.py`, `test_waiter_pool.py`, `expected_output.json` (timings vary by machine), `langgraph_probe.py`, `langgraph_probe_output.txt`.

## Prerequisites

Python 3.11 or newer; tested with Python 3.13 on Windows. See `requirements.txt` for pinned packages. No model provider is called and no credentials are needed.

## Run

```
python waiter_pool.py
python -m unittest -v
# optional, per version in its own virtual environment:
pip install langgraph==1.3.0 && python langgraph_probe.py
```

## Expected results

With one worker, the pool-job waiter never sees output before its 2 s timeout; the Future waiter sees it after about 0.2 s. The recorded LangGraph probe: `stream_mode="custom"` with `max_concurrency=1` did not finish within 8 s on 1.2.25 and finished in 0.01 s on 1.3.0; `stream_mode="updates"` finished on both.

## Tests

The tests assert the single-worker starvation, that the Future waiter streams with one worker, and that a pool-job waiter makes two tasks on two workers run one after the other.

## Limitations

- The probe measured only the shapes listed; with three parallel nodes and two workers both versions started two nodes together, so the N-1 slowdown the fix description mentions was not reproduced for that graph.
- Timing thresholds in the tests are generous but still depend on the machine.
- `astream()` was not affected according to the fix description and is not probed here.
