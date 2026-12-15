# bash_errexit_exceptions

**Author: Sandeep Belgavi**

Companion to the guide *Bash set -e Does Not Stop Where You Think: Conditions, Substitutions and Counters* on aicassindra.com
(https://aicassindra.com/blogs/guides/bash_set_e_where_it_does_not_stop.html).

`errexit_cases.py` runs seventeen one-line Bash programs, each in a fresh `bash -c` with `set -e`, and records the exit status, the output and whether the line after the failure ran. A last case runs the strict header the guide recommends (`set -Eeuo pipefail`, `shopt -s inherit_errexit`, an ERR trap) around a failing function.

The cases cover the exceptions listed under `-e` in the GNU Bash manual: conditions, `&&` and `||` lists, pipelines without `pipefail`, negation, functions called in those contexts, command substitution without `inherit_errexit`, `local x=$(...)`, `((count++))` from zero, and the ERR trap with and without `-E`.

Files: errexit_cases.py, test_errexit_cases.py, recorded_run.json, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer and Bash 4.4 or newer on `PATH` (`inherit_errexit` arrived in 4.4). Recorded with Bash 5.2.26 (Git Bash) and Python 3.13.5 on Windows 11. Standard library only.

## Run

```
python errexit_cases.py
python errexit_cases.py --json
python -m unittest -v
```

## Expected results

From `recorded_run.json`:

| Case | Exit | Continued |
| --- | --- | --- |
| `false` piped into `true` | 0 | yes |
| same with `pipefail` | 1 | no |
| failing function called plainly | 1 | no |
| same function called in `if` | 0 | yes, its next line ran |
| same function on the left of an OR list | 0 | yes, and the right side did not run |
| `x=$(false; echo ...)` | 0 | yes |
| same with `inherit_errexit` | 1 | no |
| `local x=$(false)` | 0 | yes |
| `local x; x=$(false)` | 1 | no |
| `((count++))` from 0 | 1 | no |
| `[ -f missing ] && echo found` as a function's last line | 1 | no |
| ERR trap, failing function, no `-E` | 1 | no, and the trap did not fire |
| same with `-E` | 1 | no, the trap fired |
| strict header | 1 | no; prints `n=1` and `failed at line 5: false` |

The guide quotes line 6 for the header case because its script file starts with a shebang line; here the body runs through `bash -c`.

## Tests

Five tests, skipped when `bash` is not on `PATH`: every case's exit status and continuation against the recording, the function-in-condition output, the `local` masking pair, the counter, and the strict header.

## Limitations

- Behaviour differs across shells and Bash versions, and in POSIX mode (`inherit_errexit` is on there). Run it on the Bash in your images.
- Each case is one isolated line; real scripts combine them.
- `/nonexistent` is assumed not to exist.
