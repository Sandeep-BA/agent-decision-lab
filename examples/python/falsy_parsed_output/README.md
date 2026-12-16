# falsy_parsed_output

**Author: Sandeep Belgavi**

Companion to the guide *Structured Output: Zero, False and Empty Lists Are Answers, Not Missing Ones* on
aicassindra.com (https://aicassindra.com/blogs/llm/structured_output_falsy_answers_not_missing.html).

anthropic-sdk-python 2.19.0 (December 9, 2026) fixed `parsed_output` returning `None` for answers that parse to
`[]`, `0` or `False` (commit 85323578bd36ee508c4686a288fc594b2520bfba). This example measures that and shows the same
bug class in application code.

- `sdk_probe.py` calls `client.messages.parse()` against an in-process mock transport, so no request leaves the
  machine and no real API key is used. Each canned response carries one answer; the probe prints the text block's
  `parsed_output` and the message-level `parsed_output`.
- `presence.py` holds the guide's sentinel-based helpers and a toy wrapper pair: one with the common bugs
  (truthiness checks, `or` defaults, retry-until-truthy) and one that tests presence.

Files: sdk_probe.py, presence.py, test_falsy_answers.py, recorded_sdk_probe.txt, requirements-2.18.0.txt,
requirements-2.19.0.txt, .env.example.

## Prerequisites

- Helpers and toy tests: Python 3.10 or newer, standard library only.
- SDK probe: Python 3.13 recommended (recorded with 3.13.5 on Windows 11), one virtual environment per version:

```
python -m venv .venv-218 && .venv-218/bin/pip install -r requirements-2.18.0.txt
python -m venv .venv-219 && .venv-219/bin/pip install -r requirements-2.19.0.txt
```

On Windows use `.venv-218\Scripts\pip`. Both files were resolved with only packages published on or before
2026-12-12. No credentials are needed; `.env.example` is empty on purpose.

## Run

```
python -m unittest -v
.venv-218/bin/python sdk_probe.py
.venv-219/bin/python sdk_probe.py
.venv-219/bin/python -m unittest -v
```

## Expected results

`recorded_sdk_probe.txt`:

| Model text | Requested type | Block value | Message value, 2.18.0 | Message value, 2.19.0 |
| --- | --- | --- | --- | --- |
| `[]` | `list[int]` | `[]` | `None` | `[]` |
| `[]` | `list[str]` | `[]` | `None` | `[]` |
| `0` | `int` | `0` | `None` | `0` |
| `false` | `bool` | `False` | `None` | `False` |
| `""` | `str` | `''` | `None` | `''` |
| `[3]` | `list[int]` | `[3]` | `[3]` | `[3]` |
| `7` | `int` | `7` | `7` | `7` |

## Tests

Five tests. Four always run and pass on Python 3.13.5: the safe wrapper returns every falsy answer on the first
call, the naive wrapper retries three times and replaces each with the default, a genuinely missing answer is still
missing, and `damaged_count` accepts zero. The fifth runs only when `anthropic` is installed and checks the installed
version's behaviour; it passed in both pinned environments.

## Limitations

- The probe uses a mock transport, so it tests the SDK's parsing path, not the API or a model.
- Only the synchronous `messages.parse()` path is probed; the fix commit also covers `beta.messages`.
- The toy wrappers are illustrations. Search your own code for the patterns the guide lists.
