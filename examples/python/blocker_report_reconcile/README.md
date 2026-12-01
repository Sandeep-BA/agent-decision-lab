# An Agent Can Finish With a Confident Report and an Unreported Blocker: Check the Report Against What Ran

Author: **Sandeep Belgavi**.

Original teaching example, companion to *An Agent Can Finish With a Confident Report and an Unreported Blocker: Check the Report Against What Ran* (https://aicassindra.com/blogs/agents/agent_blocker_disclosure_independent_record.html).

`reconcile.py` compares six synthetic agent runs at Belgavi's Book Store with their final reports. The harness record lists file reads and writes, unavailable tools and check exit codes; the report lists edited files, passed checks and blockers. Each run is accepted, accepted as partial, or rejected for an unsupported completion claim or a missing obstacle.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`. Five of six reports say done; one is accepted, one honest partial is accepted as partial, two are rejected for unsupported completion claims (a file that does not exist, a check that exited 1) and two for obstacles missing from the report (an unavailable test runner, an unavailable search tool).

## Limitations

No model is called; reports are written to cover the cases in the GPT-6.2 system card. Blocker matching by target name is deliberately simple; prefer structured blocker entries. All data is synthetic. Views are my own and do not represent any employer, past or present.
