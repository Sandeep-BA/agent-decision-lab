# ADK Eval Judges Were Reading the Model Thoughts: The 7 November Fix and How to Re-Baseline Scores

Author: **Sandeep Belgavi**.

Original teaching example, companion to *ADK Eval Judges Were Reading the Model Thoughts: The 7 November Fix and How to Re-Baseline Scores* (https://aicassindra.com/blogs/adk/adk_eval_judges_scored_thought_parts.html).

`rebaseline.py` works on plain dictionaries shaped like google.genai `Content`: `all_text` joins every text part (ADK 2.14.0 behaviour in the affected metrics), `visible_text` skips parts marked `thought` (the 7 November fix on main), and `rebaseline` re-scores stored responses with a simple rubric check both ways. `live/thought_probe.py` calls ADK's own `get_text_from_content` offline; the recordings are from google-adk 2.14.0 and from commit dd7161f, with lock files.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
pip install -r live/requirements-live.txt && python live/thought_probe.py   # optional; records ADK's helper
```

## Expected output

`expected.json`: 4 of 5 stored responses change score (two up, two down) while the mean stays 0.6, and the response without thoughts does not move. Recorded: 2.14.0 returns the thought text joined to the answer; dd7161f returns the answer alone and an empty string for a thought-only response.

## Limitations

A rubric check stands in for an LLM judge, so it shows which cases move, not by how much a real judge would. All data is synthetic. Views are my own and do not represent any employer, past or present.
