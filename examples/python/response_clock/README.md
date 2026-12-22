# response_clock

**Author: Sandeep Belgavi**

Companion to the guide *An Agent Can Pause the Response Clock by Changing a Status* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_response_clock_derived_from_events.html).

`clock.py` computes the response time of a help-desk case in two ways from the same event log: from status changes alone, and from evidence events, where a pause needs a message that was really sent to the customer. It names pauses without evidence and measures how many late cases the status clock hides on 2000 synthetic cases.

Files: clock.py, test_clock.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13 on Windows 11.

## Run

```
python clock.py
python -m unittest -v
```

## Expected output

```
CASE-9421 {'status': 180, 'evidence': 540, 'wall': 660} unsupported ['e6']
  at minute 200 {'status': 80, 'evidence': 80, 'wall': 200}
  at minute 300 {'status': 120, 'evidence': 180, 'wall': 300}
  at minute 500 {'status': 120, 'evidence': 380, 'wall': 500}
  at minute 600 {'status': 120, 'evidence': 480, 'wall': 600}
habit 0.0 {'late': {'status': 93, 'evidence': 93, 'wall': 1304}, 'hidden': 0, 'flagged': 0}
habit 0.25 {'late': {'status': 95, 'evidence': 302, 'wall': 1382}, 'hidden': 207, 'flagged': 363}
habit 0.5 {'late': {'status': 94, 'evidence': 512, 'wall': 1481}, 'hidden': 418, 'flagged': 692}
habit 1.0 {'late': {'status': 87, 'evidence': 856, 'wall': 1624}, 'hidden': 769, 'flagged': 1216}
```

## Tests

Seven tests: the worked case, the unsupported pause, replay in any arrival order, and the measured table for four rates of unsupported pauses.

## Limitations

- Synthetic cases; the rate of unsupported pauses is an input, not an observation of any agent.
- Wall-clock minutes only, without business hours or holidays.
- One customer channel per case.
