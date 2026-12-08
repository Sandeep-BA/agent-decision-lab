# tool_catalog_scaling

**Author: Sandeep Belgavi**

Companion to the guide *Tool Catalog Size and Tool Selection: Measure Before You Add the Sixtieth Tool* on
aicassindra.com (https://aicassindra.com/blogs/agents/tool_catalog_size_selection_accuracy.html).

Measures whether a model still picks the right tool as the catalog grows from 6 to 24 to 60 tools, on a synthetic
Belgavi's Book Store help-desk catalog: six core "order help" tools, twelve near neighbours that overlap in meaning,
and forty-two other help-desk tools. Twenty-four requests, four per core tool, avoid the tool names.

- `catalog.py`: the catalog, the deterministic ordering per size and the 24 requests with their expected tool.
- `probe.py`: the live run against a local Ollama server (`/api/chat` with `tools`, temperature 0, seed 7,
  `num_ctx` 16384). Standard library only. Only call servers you are allowed to call.
- `recorded-run-qwen2.5-1.5b.json`, `recorded-run-llama3.2-3b.json`: the two runs used in the guide, recorded on
  2026-12-08 with Ollama 0.40.18 on one laptop GPU.
- `demo.py`: summarises recordings (correct per size, median prompt tokens, confusion pairs), plus `STEP_TOOLS`,
  `tools_for` and `regression_check`. `expected_output.json` is its output for the two recordings.
- `test_demo.py`: pins the recorded results and checks the helpers. It does not call a model.

## Prerequisites

Python 3.11 or newer, standard library only. A live run needs a local Ollama server with the model pulled;
copy `.env.example` only if you want to keep the server address in your shell.

## Run

```
python demo.py
python -m unittest -v
python probe.py http://127.0.0.1:11434 qwen2.5:1.5b "Ollama 0.40.18" > my-run.json   # live, optional
python demo.py my-run.json
```

| Model | 6 tools | 24 tools | 60 tools | Median prompt tokens |
| --- | --- | --- | --- | --- |
| qwen2.5:1.5b | 22 of 24 | 22 of 24 | 23 of 24 | 488 / 1,429 / 3,108 |
| llama3.2 3B | 23 of 24 | 23 of 24 | 17 of 24 | 514 / 1,498 / 3,250 |

At 60 tools, five of llama3.2's seven errors chose a near neighbour that the 24-tool catalog also contained; four of those five requests were answered correctly at 24 tools.

## Limitations

- Two small local models, one seed, temperature 0, 24 synthetic requests and one synthetic catalog. This is a
  method and a direction, not a model ranking or a general threshold.
- Renaming two unrelated distractors in an earlier run the same day moved the results by one or two requests.
- No hosted model was called. Prompt token counts are Ollama's `prompt_eval_count`.
