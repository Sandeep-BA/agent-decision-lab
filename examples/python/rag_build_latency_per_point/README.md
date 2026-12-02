# AutoRAGBench, 19 November 2026: Agent-Built Retrieval Scores Higher but Retrieves Slower, So Report Seconds per Point

Author: **Sandeep Belgavi**.

Original teaching example, companion to *AutoRAGBench, 19 November 2026: Agent-Built Retrieval Scores Higher but Retrieves Slower, So Report Seconds per Point* (https://aicassindra.com/blogs/agents/autoragbench_latency_per_point_checkpoint_selection.html).

`latency.py` takes the nine-task average scores from Table II of AutoRAGBench (arXiv 2611.25582v1, submitted 19 November 2026) and the mean retrieval latencies stated in its Section VI-C, finds the systems no other system beats on both score and latency, and reports the milliseconds of retrieval latency paid for each extra point along that frontier and the best system within a latency budget. Three latencies the paper gives only as a step or a ratio are derived and marked. The second part is a synthetic six-hour build history: it compares keeping the checkpoint frozen at the deadline, the one that scores best on questions the agent kept re-checking, and the one that scores best on questions it never saw.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install. No model, benchmark or credentials are needed.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: the frontier is Naive BM25 RAG, Reference RAG, Gemini 3.8 Flash and the three Sol configurations, as the paper states. Steps along it cost 25.6, 78.9, 96.9, 3.5 and 222.2 ms per point; the last step (GPT-6 Sol to GPT-6.1 Sol, +1.98 points for +0.44 s) is the most expensive. Within 1.00 s the best system is GPT-6 Sol; within 0.40 s it is Reference RAG. In the synthetic build, the deadline checkpoint has a true score of 49.86, the best on re-checked questions 51.11 (hour 5.5) and the best on fresh questions 52.69 (hour 3.5); the true peak is 53.73 at hour 4.

## Limitations

Part 1 uses averages from one paper and copies its numbers; it does not re-run the benchmark, and latency excludes answer generation, as in the paper. Part 2 is synthetic and only illustrates the selection rule. All data except the cited table values is synthetic. Views are my own and do not represent any employer, past or present.
