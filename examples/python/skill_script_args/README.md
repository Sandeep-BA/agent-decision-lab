# ADK Python 2.14 Runs Skill Scripts From Structured Arguments, Not a Shell String: What Changes for Skill Authors

Author: **Sandeep Belgavi**.

Original teaching example, companion to *ADK Python 2.14 Runs Skill Scripts From Structured Arguments, Not a Shell String: What Changes for Skill Authors* (https://aicassindra.com/blogs/adk/adk_python_2_14_skill_script_structured_args.html).

`skills/order-lookup/` is a skill written for structured arguments: a strict argparse script that declares two options, refuses abbreviations, unknown options and positionals, and validates the order id. `example.py` runs it with `subprocess` and an argument list built with the same argv rules ADK 2.14 uses (an original reimplementation, not ADK code). `live_probe.py` builds a real `SkillToolset` with a `LocalEnvironment` whose `execute` is replaced by a recorder and calls `run_skill_script`; `recorded_adk_2_13_0.json` and `recorded_adk_2_14_0.json` are its output on google-adk 2.13.0 and 2.14.0, with the local skills path replaced by `<skills_folder>`.

## Prerequisites

CPython 3.11 or newer for the offline example and tests (standard library only). The live probe needs google-adk (`requirements-live.txt`; the recorded environments are in `requirements-live-2.13.0.lock.txt` and `requirements-live-2.14.0.lock.txt`).

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
python live_probe.py > recorded_adk_2_14_0.json   # optional, inside a venv with google-adk installed
```

## Expected output

`expected.json`: two valid calls succeed; a semicolon value, a command substitution, an extra option, an abbreviation and a stray positional all exit with code 2. Recorded: 2.13.0 declares a required `command` and passes it verbatim; 2.14.0 declares `args`, `short_options` and `positional_args`, rejects `command` with INVALID_ARGUMENTS and quotes every value into one shell word.

## Limitations

The probe never executes a script and calls no model; it records what the tool would hand to the environment. All data is synthetic. Views are my own and do not represent any employer, past or present.
