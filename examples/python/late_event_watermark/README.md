# late_event_watermark

**Author: Sandeep Belgavi**

Companion to the guide *An Agent Decided Before the Late Event Arrived: Decide at a Watermark* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_late_events_decision_watermark.html).

`watermark.py` generates 400 synthetic return cases with scan and damage events, delays some of them, and compares three decision policies: decide on arrival, after a fixed wait, or when an event-time watermark passes the end of the window, with an amendment for late in-window events.

Files: watermark.py, test_watermark.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13 on Windows 11.

## Run

```
python watermark.py
python -m unittest -v
```

## Expected output

```
policy      wrong first  amendments  wrong final  median wait after window  max
on_arrival          109           0          109                       -12   25
fixed_wait            4           0            4                        11   47
watermark             4           4            0                         9   25
watermark, allowed lateness from 0 to 40 minutes (tail delays up to 40):
  lateness  0: wrong first   5, amendments   5, median wait   3
  lateness  3: wrong first   5, amendments   5, median wait   6
  lateness  6: wrong first   4, amendments   4, median wait   9
  lateness 12: wrong first   3, amendments   3, median wait  15
  lateness 24: wrong first   1, amendments   1, median wait  26
  lateness 40: wrong first   0, amendments   0, median wait  44
```

## Tests

Five tests: the default table, amendments repair every late in-window report, an allowed lateness at least as large as the largest delay makes no wrong first decision, the policies agree when no event is late, and the reference decision ignores reports outside the window.

## Limitations

- Synthetic delays: uniform up to 6 minutes, with a 5 percent tail up to 40 minutes. Real distributions are lumpier.
- One damage event per case at most; amendments only lower a refund.
- No idle-source handling; one stream feeds the watermark.
