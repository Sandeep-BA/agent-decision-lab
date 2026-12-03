# Wrap the Agent Loop in a Statechart Region: Cancel, Deadline and Escalation Declared Once for Every Step

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/system_design/agent_statechart_hierarchical_states.html.

`statechart.py` is a small hierarchical state machine: `plan`, `act` and `observe` sit inside a compound `working` state, `cancel`, `deadline` and `escalate` are declared once on `working`, a child transition wins over its parent (inner-first, as in SCXML), and `working.H` is a shallow history state that resumes the step that was active. `compensating` sits outside `working`, so a deadline cannot interrupt an undo.

Prerequisites: CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). Standard library only; `requirements.txt` is intentionally empty. `.env.example` documents that nothing is read from the environment. No network, no credentials and no model call.

From this directory:

```text
python statechart.py
python -m unittest -v test_statechart.py
```

Expected output: `expected.json` (eight scenarios with their transition logs; the statechart declares 3 cross-cutting transitions where a flat loop needs 9). The tests assert every step against every cross-cutting event.

Limitations: events stand in for the agent's outputs; there is no agent, timer or persistence. Deep history, parallel regions and durable timers are out of scope. Views are my own and do not represent any employer, past or present.
