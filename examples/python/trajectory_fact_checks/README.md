# Agent Errors Enter Early and the Evidence Against Them Is Usually Already in the Trace

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Agent Errors Enter Early and the Evidence Against Them Is Usually Already in the Trace* (https://aicassindra.com/blogs/agents/agent_errors_enter_early_trajectory_study.html).

`checks.py` applies four harness rules to recorded runs, after arXiv 2611.13254 (9 November 2026): refuse unsourced facts, compare stated facts with the system of record at each step, flag steps that keep using a belief after an observation contradicted it, and classify a final answer printed by the harness after a crash as `harness_terminated` rather than an agent answer.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: of five synthetic refund runs, one is a clean agent answer; one states a total of 1,810 against a record of 1,180, is contradicted at step 1 and keeps using the wrong total at steps 3 and 4 after step 2 observed 1,180; one states a delivery date without a source; one ends with a harness-printed answer after a provider error and is counted as harness-terminated; one ends without an answer. The summary counts 4 agent-attributable runs and 1 harness-terminated run.

## Limitations

The runs are synthetic and constructed to exercise each check once. Real trajectories carry facts in free text and need extraction with its own errors. All data is synthetic. Views are my own and do not represent any employer, past or present.
