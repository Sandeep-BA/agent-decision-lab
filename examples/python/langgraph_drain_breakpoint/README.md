# langgraph_drain_breakpoint

**Author: Sandeep Belgavi**

Companion to the guide *LangGraph 1.3.2: A Drain Beside a Breakpoint No Longer Resumes Past Approval* on aicassindra.com
(https://aicassindra.com/blogs/agents/langgraph_1_3_2_drain_beside_breakpoint.html).

`probe_breakpoint.py` requests a drain while a subgraph stops at an interrupt-before breakpoint, then applies the documented supervisor policy of resuming drained runs with invoke(None). `probe_rerun.py` checks whether a drained subgraph reruns a step that already finished. `step_outcome.py` is a small model of how a supervisor should tell a drain from an approval stop.

Files: probe_breakpoint.py, probe_rerun.py, probe_*_langgraph_1.3.1.json, probe_*_langgraph_1.3.2.json, step_outcome.py, test_step_outcome.py, expected_output.json.

## Prerequisites

Python 3.11 or newer; tested with Python 3.13 on Windows. Pinned packages in requirements.txt. No model is called.

## Run

```
pip install -r requirements.txt
python probe_breakpoint.py
python probe_rerun.py
python -m unittest -v
# compare with a second environment: pip install langgraph==1.3.1
```

## Expected results

With 1.3.1 the drained run is resumed automatically and issue_refund runs past the breakpoint; with 1.3.2 the run is left waiting for approval. In the rerun probe the synchronous path ran open_ticket twice on 1.3.1 and once on 1.3.2; the async path ran it once on both.

## Tests

The tests check that an interrupt outranks a drain, that an error outranks both, that the old precedence resumes past the breakpoint, and the recorded probe outputs.

## Limitations

- The probes use plain Python nodes and an in-memory checkpointer.
- The Agent Server itself is not used; its resume policy is reproduced from the pull request text.
