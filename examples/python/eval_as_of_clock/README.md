# An Agent Eval Case With a Date-Dependent Answer Goes Stale: Pin an As-Of Clock in Fixtures and Tools

Author: **Sandeep Belgavi**.

Original teaching example, companion to *An Agent Eval Case With a Date-Dependent Answer Goes Stale: Pin an As-Of Clock in Fixtures and Tools* (https://aicassindra.com/blogs/agents/agent_eval_as_of_clock_stale_cases.html).

`evalclock.py` runs six return-eligibility eval cases written on 2026-10-20 under two harnesses: one whose tool reads the run date (standing for the machine clock) and one where each case carries an `as_of` date passed to the tool. It also runs boundary variants (day 29, 30 and 31) and an off-by-one version of the rule.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`. With the wall clock, CASE-6103 fails on 2026-10-31 and four cases fail on 2026-11-18 and later, with no code change. The pinned harness passes all six on every run date. The off-by-one rule is caught by the boundary variant CASE-6101/day 30.

## Limitations

The agent is a stand-in that repeats the tool answer, so every failure is the eval's. One date rule only. All data is synthetic. Views are my own and do not represent any employer, past or present.
