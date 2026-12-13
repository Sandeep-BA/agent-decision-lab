# langgraph_failed_save_stop

**Author: Sandeep Belgavi**

Companion to the guide *LangGraph 1.3.3: An Async-Durability Run Now Stops After a Failed Checkpoint Save* on aicassindra.com
(https://aicassindra.com/blogs/agents/langgraph_1_3_3_async_durability_failed_save.html).

`failed_save.py` builds a four-node refund graph for a Belgavi's Book Store help-desk case (thread `CASE-4107`): `lookup_order`, `draft_refund`, `issue_refund`, `notify_customer`. Each node only records its name, standing in for a side effect. The checkpointer subclasses `InMemorySaver` and raises `ConnectionError` on a chosen `aput` call after a 10 ms delay. No model provider is called.

Files: failed_save.py, test_failed_save.py, expected_output_1.3.2.json, expected_output_1.3.3.json, expected_output.json (copy of the 1.3.3 recording).

## Prerequisites

Python 3.11 or newer; recorded with CPython 3.13.5 on Windows. `requirements.txt` pins langgraph 1.3.3 and langgraph-checkpoint 4.3.2. To see the old behaviour, install `langgraph==1.3.2` in a second virtual environment.

## Run

```
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt     # bin/python on Linux and macOS
.venv/Scripts/python failed_save.py
.venv/Scripts/python -m unittest -v
```

## Expected results

The second `aput` call saves the checkpoint for step 0, so failing it means nothing after the input is durable.

| Scenario | 1.3.2 nodes run | 1.3.3 nodes run |
| --- | --- | --- |
| async, failure known before `draft_refund` returns | all four | `lookup_order`, `draft_refund` |
| async, failure known after all nodes | all four | all four |
| sync, step-0 save fails | none | none |

Every scenario raises `ConnectionError: save 2 failed` to the caller, makes two `aput` calls, and leaves only checkpoint step -1 stored.

## Tests

Five tests: the recording for the installed version, the error and stored checkpoints, the stop before `issue_refund` (or, on 1.3.2, the continued work), fast nodes finishing before the failure is known, and sync durability.

## Limitations

- The second scenario depends on timing: nodes that finish within the 10 ms save delay. A slower machine or slower nodes could change which nodes run.
- Failures of `put_writes` are not probed; the upstream pull request notes they still surface only when the run ends.
- The in-memory saver stands in for a real database checkpointer; check what your own checkpointer does on a lost connection.
