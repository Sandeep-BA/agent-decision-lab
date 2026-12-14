# per_case_serialization

**Author: Sandeep Belgavi**

Companion to the guide *One Case, One Agent Run at a Time: Per-Case Serialization With Message Groups* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_per_case_serialization_message_groups.html) and to the lab *Per-case serialization of agent runs: groups and coalescing*
(https://aicassindra.com/labs/system_design/per_case_agent_serialization.html).

`case_groups.py` is a deterministic, one-second-tick simulation of agent workers taking help-desk events from one FIFO queue. CASE-9300 is hot and receives several updates in quick succession; every other case gets one event. Each agent run reads the case when it starts and writes a decision a fixed number of seconds later. A decision is stale when another run for the same case wrote after this run read the case. Three policies:

- `free`: any idle worker takes the oldest event, even if its case has a run in flight;
- `per_case`: one run per case at a time, as message groups, sessions or partition keys provide;
- `per_case_coalesce`: per case, and a worker also absorbs the queued events of the same case.

The lab's JavaScript model implements the same rules. It was compared with this file over 2,160 input combinations with no differences, and its node test asserts the recorded rows below.

Files: case_groups.py, test_case_groups.py, expected_output.json, requirements.txt, .env.example.

## Prerequisites

Python 3.11 or newer; recorded with Python 3.13.5 on Windows 11. Standard library only.

## Run

```
python case_groups.py
python -m unittest -v
```

## Expected results

Defaults: 4 cases, 3 hot updates 2 s apart, 6-second runs, 3 workers.

| Policy | Runs | Overlapping | Stale | Longest wait | Last decision |
| --- | --- | --- | --- | --- | --- |
| free | 6 | 2 | 2 | 3 s | 14 s |
| per_case | 6 | 0 | 0 | 8 s | 18 s |
| per_case_coalesce | 5 | 0 | 0 | 4 s | 13 s |

Hot case (6 updates 1 s apart, 10-second runs): free 5 stale decisions, longest wait 16 s; per_case 0 stale, longest wait 45 s, last decision at 60 s; coalescing 5 runs, 4 updates absorbed, longest wait 9 s. `expected_output.json` holds all three scenarios.

## Tests

Six tests: the recorded scenarios, the stale decisions under the free policy, the waiting cost of per-case serialization, coalescing, invariants over a grid of 729 input combinations per policy, and input validation.

## Limitations

- Fixed run times, one-second ticks and a simple staleness rule. Real runs vary and brokers differ in how they hold a group.
- A stuck run would block its case forever here; real systems need a lease or visibility timeout.
- Coalescing changes meaning: record which events each run absorbed, and never merge events that need their own audit record.
- The numbers compare policies under these inputs; they are not measurements of any broker or help desk.
