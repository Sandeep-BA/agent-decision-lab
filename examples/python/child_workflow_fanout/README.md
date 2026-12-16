# child_workflow_fanout

**Author: Sandeep Belgavi**

Companion to the guide *Agent Plans as Child Workflows: Bounded Fan-Out Without Blowing the History* on
aicassindra.com (https://aicassindra.com/blogs/system_design/agent_subtasks_child_workflows_bounded_fanout.html)
and to the lab *Child workflow fan-out: batch size, window and parent history*
(https://aicassindra.com/labs/system_design/child_workflow_fanout.html).

- `fanout_probe.py` runs 40 synthetic subtasks on a local Temporal dev server three ways (activities in the parent,
  one child workflow per item, children of 10 items, with at most 8 in flight) and counts the parent's history
  events. It then terminates a parent with three running children, one per parent close policy, and reads back each
  child's status.
- `fanout_model.py` is the arithmetic model behind the lab: parent and child history size, pending peak, makespan
  and what a stop leaves behind under each close policy. It was compared with the lab's JavaScript model over
  10,368 input combinations with no differences.

Files: fanout_probe.py, fanout_model.py, test_fanout_model.py, recorded_probe_output.txt, expected_output.json,
requirements.txt, .env.example.

## Prerequisites

- Model and tests: Python 3.10 or newer, standard library only.
- Probe: `pip install -r requirements.txt` (temporalio 1.38.0). The SDK downloads and starts the Temporal dev server
  (recorded with CLI 1.10.2, server 1.32.3, in-memory persistence). Recorded with Python 3.13.5 on Windows 11.

## Run

```
python fanout_model.py
python -m unittest -v
python fanout_probe.py
```

## Expected results

From `recorded_probe_output.txt` (40 items, window 8):

| Shape | Parent history events | Workflow tasks |
| --- | --- | --- |
| 40 activities in the parent | 140 | 6 |
| 40 child workflows, one item each | 164 | 14 |
| 4 child workflows, 10 items each | 26 | 4 |

After terminating the parent: the `TERMINATE` child is `TERMINATED`, the `REQUEST_CANCEL` child `COMPLETED` (it
caught the cancellation), the `ABANDON` child `RUNNING` (the probe then terminates it).

`python fanout_model.py` for a 3,000-item plan, window 20, 2 s per item:

```
default            within_limits            parent~   107 child~ 335 done  3000 mid-way   0 no-reader    0
activities         within_limits            parent~  9455 child~   0 done  3000 mid-way   0 no-reader    0
child_per_item     within_limits            parent~  9905 child~  11 done  3000 mid-way   0 no-reader    0
activities_20000   history_limit_exceeded   parent~ 63005 child~   0 done 20000 mid-way   0 no-reader    0
wide_window        pending_limit_exceeded   parent~  9011 child~  11 done  3000 mid-way   0 no-reader    0
stop_terminate     half_done_items          parent~   107 child~ 335 done  2500 mid-way 100 no-reader    0
stop_cancel        within_limits            parent~   107 child~ 335 done  2600 mid-way   0 no-reader    0
stop_abandon       within_limits            parent~   107 child~ 335 done  3000 mid-way   0 no-reader 1000
probe_shape        within_limits            parent~    23 child~  65 done    40 mid-way   0 no-reader    0
```

## Tests

Seven tests, all passing on Python 3.13.5: the expected scenarios, the activity shape equal to the measurement
(140 events, 6 tasks), the child shapes at or below the measurement, the recorded close-policy statuses, item
conservation over 108 combinations, batching keeping 20,000 items under 700 parent events, and input validation.

## Limitations

- The model's workflow-task count is a lower bound; the probe measured 164 and 26 parent events where the model
  gives 155 and 23. Timing of completions changes the real count.
- Items never fail; retries, heartbeats, signals and queries are not modelled.
- Limits are Temporal's documented defaults; a self-hosted cluster or Temporal Cloud namespace may set others.
- Cancellation outcomes follow the documented policies. What your child does with a cancellation is your code.
