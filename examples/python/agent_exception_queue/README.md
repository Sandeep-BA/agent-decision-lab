# Keep Routine Work Deterministic and Route Exceptions to Agents

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Keep Routine Work Deterministic and Route Exceptions to Agents* (https://aicassindra.com/blogs/system_design/agent_exception_queue_straight_through.html).

`example.py` models a returns desk where deterministic rules pass most records straight through and only rejected records reach a person or an agent. It compares four designs (people only, agent proposes, agent applies confident fixes, every record to the agent) hour by hour and reports agent calls, unreviewed changes, wrong unreviewed changes and the review backlog. The same rules drive the interactive lab on aicassindra.com.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5). Standard library only. No model, queue or service is contacted.

## Commands

From this directory:

```text
python example.py
python example.py --write   # refresh expected.json
python -m unittest -v test_example.py
```

## Expected output

`expected.json` holds the metrics for each scenario in `fixtures.json`. For the default shift: people only end with a backlog of 400; proposals clear it with 640 agent calls; auto-apply writes 16 wrong changes unreviewed; routing every record to the agent makes 16,000 calls and replaces 15,360 rule decisions.

## Limitations

Whole-hour steps, uniform arrivals and floor rounding. Agent confidence and error rates are inputs, not measurements of any model. Reviews are assumed correct. All data is synthetic. Views are my own and do not represent any employer, past or present.

## Configuration

The accompanying `.env.example` documents optional settings. Offline tests need no secrets.
