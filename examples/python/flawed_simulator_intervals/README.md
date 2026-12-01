# A Good Fit From a Flawed Simulator Is Not a Right Answer: Score Agent Intervals and Where the Agent Measured

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Good Fit From a Flawed Simulator Is Not a Right Answer: Score Agent Intervals and Where the Agent Measured* (https://aicassindra.com/blogs/agents/agent_flawed_simulator_interval_score.html).

`model.py` is an original toy of the mechanism in SciResearch-Eval (arXiv 2611.21541): a property whose true value rises with heating, a simulator that ignores the rise, five estimation strategies and the proper interval score of Gneiting and Raftery on a log10 scale. `example.py` also reproduces the paper's four worked interval scores. The same model runs in the browser lab at https://aicassindra.com/labs/llm/flawed_simulator_interval_score.html.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`. Paper rows: 0.025, 0.602, 2.66 and 8.66. Over 60 seeded tasks, pooling every experiment covers 0 percent (score 4.65) and a three times wider interval still covers 0 percent; gentle experiments cover 76.7 percent; five gentle repeats cover 43.3 percent; extrapolating to zero heating covers 96.7 percent; a correct simulator covers 95 percent.

## Limitations

Invented one-parameter physics; nothing here reproduces the benchmark's environment or numbers. The benchmark's own code and data are released by its authors under their license and are not copied here. All data is synthetic. Views are my own and do not represent any employer, past or present.
