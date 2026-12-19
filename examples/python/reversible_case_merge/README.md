# reversible_case_merge

**Author: Sandeep Belgavi**

Companion to the guide *Let an Agent Propose a Case Merge, but Keep the Merge Reversible* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_merge_duplicate_cases_reversible.html).

`case_merge.py` merges duplicate help-desk cases by writing a redirect row instead of rewriting notes. An agent proposes a merge with the versions it read; rules accept it or refuse it with a stable code; deleting the redirect undoes it. The data is an in-memory SQLite database.

Files: case_merge.py, test_case_merge.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13 on Windows 11.

## Run

```
python case_merge.py
python -m unittest -v
```

## Expected output

```
202 into 201          ok CASE-201
204 into 201          refused DIFFERENT_CUSTOMER
203 into 202, stale   refused STALE_READ
203 into 202, re-read ok CASE-201
201 into 203          refused WOULD_CYCLE
view of 202           CASE-201 ['CASE-201', 'CASE-202', 'CASE-203'] 4 notes
after undo, CASE-201  CASE-201 1 notes
after undo, CASE-202  CASE-202 3 notes
after undo, CASE-203  CASE-202 3 notes
```

## Tests

Seven tests: refusal codes leave no rows behind, cycles and double merges are refused, undo returns every note to the id it was written to, a second undo is refused, rewriting children cannot be undone, flattened redirects undo the wrong group, and a refund on the absorbed case needs a person.

## Limitations

- No model is called; the proposals are fixed inputs.
- Only notes are resolved through redirects. A real store also has attachments, tasks and search documents.
- The undo function does not record who asked for it.
