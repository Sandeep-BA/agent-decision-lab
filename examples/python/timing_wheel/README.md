# timing_wheel

**Author: Sandeep Belgavi**

Companion to the guide *Hashed Timing Wheels: Tick, Slots and What One Slow Callback Does* on aicassindra.com
(https://aicassindra.com/blogs/threading/hashed_timing_wheel_timers.html).

`wheel.py` is a deterministic model of a hashed timing wheel with one worker thread. It places nine timers in slots with a round counter, advances tick by tick and reports lateness, entries examined and the effect of one blocking callback. The interactive lab uses the same rules. The recorded Netty run is in `examples/java/hashed_wheel_timer`.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: wheel.py, vectors.json, test_wheel.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only.

## Run

```
python wheel.py
python -m unittest -v
python wheel.py --vectors > vectors.json
```

## Expected output

`expected_output.txt`: nine settings with the worst lateness, ticks, entries examined and lateness per timer.

## Tests

Eight tests: never early and at most one tick late, slots change work but not lateness, a blocked callback, cancellation, each timer fires once, input limits, current vectors, and agreement within 25 ms with the recorded Netty run.

## Limitations

- Simulated time. Thread wake-up delay, garbage collection and concurrent inserts are not modelled.
- All timers start at time zero. Hierarchical wheels are not modelled.
- Cancelled timers are removed at once; Netty removes them on a later tick.
