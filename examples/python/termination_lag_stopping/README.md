# Coding Agents Solve Early but Stop Late: Record the Patch After Every Step and Measure Termination Lag

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Coding Agents Solve Early but Stop Late: Record the Patch After Every Step and Measure Termination Lag* (https://aicassindra.com/blogs/agents/coding_agent_termination_lag.html).

`model.py` is a seeded model of coding-agent runs with a first correct patch, post-fix verification, exploration and edits that can break or repair the patch, own tests with a sensitivity and a false-pass rate, and three stopping rules (the agent's own stop, the first passing own test, k quiet passes) plus an option to submit the last patch that passed an own test. The interactive lab on aicassindra.com runs the same model in the browser.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: of 400 runs with seed 11, 221 reach a correct patch (69.7 percent at the first edit), the agent's stop solves 208 with a median lag of 20 steps (55 percent of the run) and 13 runs end broken; two quiet passes solve 218, save 24.2 percent of steps and lose none; the first own pass saves 46.2 percent and loses 11 solved runs (37 with a 0.35 false-pass rate); keeping the last passing snapshot solves 214.

## Limitations

Own tests are independent coin flips, unlike real tests. Shape loosely follows arXiv 2611.14960; the numbers are not the paper's. All data is synthetic. Views are my own and do not represent any employer, past or present.
