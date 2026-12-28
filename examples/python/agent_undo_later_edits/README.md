# agent_undo_later_edits

**Author: Sandeep Belgavi**

Companion to the guide *Undo an Agent Edit After Someone Else Changed the Record* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_undo_after_later_edits.html).

`undo.py` takes one case record, one agent edit and up to four later edits by people, and undoes the agent edit in six ways. Each result is compared with the record that the same later edits would have produced without the agent edit.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: undo.py, vectors.json, test_undo.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only.

## Run

```
python undo.py
python -m unittest -v
python undo.py --vectors > vectors.json
```

## Expected output

`expected_output.txt`: over 54 combinations of later edits, restoring the record leaves a wrong field in 52, the value check in 18, and the version check in none, at the cost of 108 questions.

## Tests

Seven tests: no later edits, the lost owner change, added and set amounts, a confirmation, the summary, invalid settings, and `vectors.json` is current.

## Limitations

- One record, one agent edit, at most one later edit per field.
- The reference assumes that people would have made the same edits without the agent edit.
- Counts of a chosen grid, not rates from a real system. Effects outside the record are not modelled.
