# Seal the Agent Work Set Before Declaring a Run Complete

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Seal the Agent Work Set Before Declaring a Run Complete* (https://aicassindra.com/blogs/system_design/agent_work_set_seal_completion.html).

`model.py` is a discrete-event model of one agent run: a planner admits subtasks in rounds while earlier ones finish, and a finishing subtask may spawn a child. It compares three completion rules (empty queue, quiet period, sealed barrier) with seeded synthetic durations. `workset.py` is the runtime counterpart: a thread-safe `WorkSet` with `admit`, `done`, `seal` and `wait`. The same model runs in the browser lab at https://aicassindra.com/labs/system_design/agent_work_set_seal_barrier.html.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`. With the planner pausing 1,500 ms between rounds, the empty-queue rule declares the run complete at 652 ms while 9 of 12 subtasks are still to come (last finishes at 5,261 ms). A 500 ms quiet period is still premature; a 2,000 ms quiet period is correct but waits 2,000 ms after the last subtask. The sealed barrier declares at 5,261 ms exactly, refuses a planner admission after the seal, and stays exact with children admitted before their parent finishes; children admitted after the parent finishes make it premature again (3 subtasks after the declaration).

## Limitations

One process and one event order; crashes, lost messages and clock skew are not modelled. Durations are synthetic draws, not measurements. All data is synthetic. Views are my own and do not represent any employer, past or present.
