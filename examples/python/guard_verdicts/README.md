# guard_verdicts

**Author: Sandeep Belgavi**

Companion to the guide *Combining Guard Verdicts: Deny, Error, Timeout and Abstain Are Different* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_guard_verdict_combining.html).

`combine.py` turns the verdicts of four guards (allow, deny, not applicable, abstain, error, timeout) into one decision. It compares three common one-line rules with a typed rule that returns run, block, retry later or ask a person.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: combine.py, test_combine.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only.

## Run

```
python combine.py
python combine.py --json
python -m unittest -v
```

## Expected output

`expected_output.txt`: eight situations, then counts over all 1296 combinations. "No guard denied" runs the action in 490 combinations in which a required guard was silent; the typed rule in none.

## Tests

Six tests: the situations, the conditions for a run over all combinations, a deny against a timeout, guard order, the counts, and invalid verdicts.

## Limitations

- Four guards with fixed roles; all verdicts arrive together.
- Counts of possible inputs, not probabilities.
- No guard is implemented and no language model is called.
