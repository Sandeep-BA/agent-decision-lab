# agent_workflow_simulation

**Author: Sandeep Belgavi**

Companion to the guide *Deterministic Simulation Tests for Agent Workflows: One Seed Replays the Interleaving, the Timeout and the Model Answer* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_workflow_deterministic_simulation_tests.html).

`sim.py` runs three help-desk refund cases for Belgavi's Book Store through an agent step that calls a model with a 30-second timeout and retries once on timeout. Everything nondeterministic is drawn from one seeded `random.Random`: start times, scripted model latencies, and the order of events that fall due at the same simulated second. The clock is simulated, so a thousand runs take well under a second. The invariant is one refund per case.

Files: sim.py, test_sim.py, expected_output.json.

## Prerequisites

Python 3.11 or newer; tested with Python 3.13 on Windows. Standard library only. The model is a scripted stand-in; no provider is called.

## Run

```
python sim.py
python -m unittest -v
```

## Expected results

Unfixed, 93 of seeds 0 to 999 break the invariant; the first failing seed is 4 (a 45-second answer arrives after the retry). Seed 10 fails on a tie: the answer and the timeout both fall due at t=32s, the timeout runs first, and both attempts issue a refund. Of the seeds with a 30-second answer and no 45-second one, 63 fail and 52 pass, depending only on the tie order. With the fix (discard answers from superseded attempts and an idempotency key `refund:<case>` on the payment tool), no seed fails.

## Tests

Five tests: the recorded surveys, identical traces for the same seed, seed 10's tie, the invariant on all 1,000 seeds after the fix, and the late answer being discarded.

## Limitations

- A single-threaded event loop with simulated time. Real concurrency bugs that depend on memory models or threads are outside it.
- The latency distribution is invented to make the race visible, not measured from any provider.
- A simulation only finds bugs in the code it runs; the payment tool here is a stand-in, so its own behaviour needs separate tests.
