# case_state_hysteresis

**Author: Sandeep Belgavi**

Companion to the guide *Stop an Agent Flip-Flopping a Case Between States: Hysteresis, Dwell Time and a Transition Budget* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_case_state_hysteresis_dwell_time.html).

`hysteresis.py` replays a seeded series of urgency scores for one help-desk case at Belgavi's Book Store
(96 ticks of 5 minutes; the true urgency changes at tick 48) through a deterministic state machine with four
guards: separate enter and exit thresholds, consecutive confirmations, a minimum dwell time and a transition
budget that freezes the case for a person once spent. Five presets show what each guard buys and costs. The
score generator is a Park-Miller minimal standard PRNG, identical to the one in the companion interactive lab.

Files: hysteresis.py, test_hysteresis.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13.5 on Windows 11. Standard library only. No model is called.

## Run

```
python hysteresis.py
python hysteresis.py --json
python -m unittest -v
```

## Expected output

`expected_output.txt` holds one line per preset. The confirmed preset reads:

```
confirmed    transitions= 1 false_entries= 0 urgent_ticks_before_change= 0 delay_min=25 frozen=None
```

## Tests

Eight tests, all passing on Python 3.13.5: the fixture is deterministic and bounded, the naive threshold flips 11 times, hysteresis cuts churn without delay, confirmations remove the false entry at a 25-minute cost, dwell alone prolongs false alarms, the budget freezes and escalates, invalid thresholds are rejected and a quiet series never transitions.

## Limitations

- The scores are synthetic with Gaussian-like noise from a fixed seed; real classifier scores are autocorrelated and drift.
- Thresholds are illustrative. Choose yours from labelled history, not from this example.
- The model has one case and one state pair; a real case model has more states and transitions.
