# n_version_agreement_gate

**Author: Sandeep Belgavi**

Companion to the guide *Two Independent Agents Must Agree Before an Irreversible Action: N-Version Checks and Correlated Errors* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_n_version_agreement_irreversible_actions.html).

`agreement.py` computes how often two binary checkers are both wrong (silent errors) and how often they
disagree (escalations) as their error correlation rises, checks the formula against a seeded 200,000-trial
simulation, and runs a deterministic comparator on four synthetic refund cases (CASE-5203 to CASE-5220): it
executes only when both checkers agree and every hard limit still holds, escalates on any disagreement and
names the field that differs.

Files: agreement.py, test_agreement.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13.5 on Windows 11. Standard library only. No model is called; the checkers are simulated.

## Run

```
python agreement.py
python agreement.py --json
python -m unittest -v
```

## Expected output

With each checker wrong 5 percent of the time, the first table line is:

```
r=0.0 silent=0.25% escalated=9.50% fewer_silent=20.0x
```

and at r=1.0 the second checker adds nothing (`fewer_silent=1.0x`).

## Tests

Seven tests, all passing on Python 3.13.5: the table matches the guide, the simulation agrees with the formula, low escalation can mean high correlation, the correlation is recovered from paired outcomes, impossible correlations are rejected, the four cases get the expected actions and an agreeing refusal stays a refusal.

## Limitations

- Two checkers with one shared error rate; real checkers differ, and the formula takes p1 and p2 separately.
- Correlation is a single number here. Real errors correlate more on hard cases than easy ones.
- The comparator compares parsed fields; free-text reasoning is not compared.
