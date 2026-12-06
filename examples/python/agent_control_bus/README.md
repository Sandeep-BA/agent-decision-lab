# Pause, Drain and Reconfigure Agent Workers Through a Control Bus

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/system_design/agent_worker_control_bus.html

An in-memory control store with versioned desired state, workers that apply changes only at step boundaries, per-worker acknowledgements, refusal of older versions, and a drain that waits for in-flight runs.

## Prerequisites

Python 3.11 or later. Standard library only.

## Commands

```text
python demo.py
python -m unittest discover -v
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

The demo publishes version 2 (refund intake paused) while worker w-05 is inside a tool call: seven of eight workers acknowledge at once, w-05 acknowledges after its step ends, and the in-flight tool call is never interrupted. A drain then reports each worker drained when its in-flight count reaches zero; a run blocked on an approval keeps one worker undrained until it is checkpointed. `recorded-output.json` is the output of `demo.py` on December 6, 2026.

## Limitations

Single process, no network, no persistence. Real control stores need durable storage, authentication of publishers and heartbeat-based worker discovery.

Views are my own and do not represent any employer, past or present.
