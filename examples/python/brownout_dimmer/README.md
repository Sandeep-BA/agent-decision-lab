# brownout_dimmer

**Author: Sandeep Belgavi**

Companion to the guide *Brownout for Agent Workflows: Skip Optional Steps Before You Reject Cases* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_workflow_brownout_optional_steps.html) and to the lab *Brownout dimmer for agent workflows: optional steps under load*
(https://aicassindra.com/labs/system_design/agent_brownout_dimmer.html).

`brownout_sim.py` is a deterministic, one-second-tick simulation. Help-desk cases for a fictional book store arrive at 4 per second for 240 s and wait in a FIFO queue for 24 model-call slots. Each case runs a 2 s required step and, when the dimmer allows, 3 s of optional steps. From 60 s to 150 s a provider incident doubles every step's duration. Every 5 s a controller reads the age of the oldest queued case: above the 10 s target it lowers the dimmer by 20 points, below half the target it raises it. The `Dimmer` class is the one printed in the guide. Four modes are compared:

- `none`: no protection;
- `shed`: reject a case on arrival when 60 cases are already queued;
- `brownout`: the dimmer only;
- `brownout_shed`: the dimmer first, shedding as the backstop.

The lab's JavaScript model implements the same rules. It was compared with this file over 1,152 input combinations with no differences.

Files: brownout_sim.py, test_brownout_sim.py, expected_output.json, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13.5 on Windows 11. Standard library only. No model provider, network or credentials.

## Run

```
python brownout_sim.py
python brownout_sim.py --json
python -m unittest -v
```

## Expected results

| Mode | Outcome | Rejected | Still queued at 240 s | Longest wait | Optional steps skipped |
| --- | --- | --- | --- | --- | --- |
| none | overloaded | 0 | 76 | 36 s | 0 of 884 |
| shed | cases_rejected | 88 | 0 | 26 s | 0 of 872 |
| brownout | degraded_optional_steps | 0 | 0 | 16 s | 224 of 960 |
| brownout_shed | cases_rejected | 5 | 0 | 16 s | 224 of 955 |

`expected_output.json` holds every field of the four rows.

## Tests

Seven tests: the recorded rows, the guide's table, no degradation without an incident, the dimmer's exact share, the controller's hysteresis band, invariants over a grid of 72 inputs (every arrival is started, rejected or still queued), and input validation.

## Limitations

- Fixed step times, fixed arrival rate and one queue. Real model latency varies per call and per prompt.
- The controller reads one signal, the oldest queued wait. Production controllers often also read error rates or provider headers.
- Skipping an optional step is assumed safe. Deciding which steps are optional is the design work the guide describes; this file does not decide it.
- The numbers compare policies under these inputs. They are not measurements of any provider or help desk.
