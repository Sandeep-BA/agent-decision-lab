# apply_diff_ambiguity

**Author: Sandeep Belgavi**

Companion to the guide *A Patch Can Change the Wrong Function When a Header Appears Twice* on aicassindra.com
(https://aicassindra.com/blogs/agents/openai_agents_0_29_apply_diff_repeated_headers.html).

`patch_check.py` applies one patch with the installed openai-agents, names the function that was changed, and compares it with the headers in the patch. It then builds two-hunk patches from the Python standard library and counts right, wrong and refused results, with a function line alone and with the class line added.

Files: patch_check.py, test_patch_check.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with openai-agents 0.28.0 and 0.29.0, each in its own virtual environment, with Python 3.13 on Windows 11. No model is called and no key is needed.

## Run

On Linux or macOS, use `.venv-new/bin/python` in place of `.venv-new/Scripts/python`.

```
python -m venv .venv-new && .venv-new/Scripts/python -m pip install -r requirements.txt
.venv-new/Scripts/python patch_check.py
.venv-new/Scripts/python -m unittest -v
python -m venv .venv-old && .venv-old/Scripts/python -m pip install openai-agents==0.28.0
.venv-old/Scripts/python patch_check.py
```

## Expected output

```
openai-agents 0.28.0
line 7: 'note = "none"' -> 'note = "checked"' inside 'def audit():'
line 12: 'status = "open"' -> 'status = "approved"' inside 'def reject():'
misplaced [(12, 'def reject():')]
def line only {'unique': {'patches': 345, 'right': 344, 'wrong': 1, 'wrong_found_by_check': 1, 'refused': 0}, 'repeated': {'patches': 506, 'right': 413, 'wrong': 93, 'wrong_found_by_check': 24, 'refused': 0}}
class line added {'unique': {'patches': 345, 'right': 345, 'wrong': 0, 'wrong_found_by_check': 0, 'refused': 0}, 'repeated': {'patches': 506, 'right': 502, 'wrong': 4, 'wrong_found_by_check': 0, 'refused': 0}}

openai-agents 0.29.0
ValueError: Ambiguous anchor. Include enough context to identify a single match.
def line only {'unique': {'patches': 345, 'right': 344, 'wrong': 0, 'wrong_found_by_check': 0, 'refused': 1}, 'repeated': {'patches': 506, 'right': 413, 'wrong': 89, 'wrong_found_by_check': 20, 'refused': 4}}
class line added {'unique': {'patches': 345, 'right': 345, 'wrong': 0, 'wrong_found_by_check': 0, 'refused': 0}, 'repeated': {'patches': 506, 'right': 502, 'wrong': 4, 'wrong_found_by_check': 0, 'refused': 0}}
```

## Tests

Six tests: header parsing, a wrong function reported, a right one accepted, the twin functions that the check cannot tell apart, and the behaviour of the installed version (the test for the other version is skipped).

## Limitations

- The patches are generated from the standard library and chosen to have repeated headers; the rates do not describe model output.
- The counts depend on the Python version, because the source files do.
- The check reads Python headers only.
