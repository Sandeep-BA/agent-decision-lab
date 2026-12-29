# items_per_prompt

**Author: Sandeep Belgavi**

Companion to the guide *Several Items in One Prompt: Answers Can Depend on the Neighbors* on aicassindra.com
(https://aicassindra.com/blogs/llm/several_items_one_prompt_neighbors.html).

`record.py` asks three small local models to label 16 messages, one per prompt and eight per prompt in five orders, with and without a JSON schema. It also places four unclear messages after seven messages of one kind. `report.py` summarises the recorded run.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: tasks.py, record.py, report.py, recorded_llama3_2_latest.json, recorded_qwen2_5_0_5b_instruct.json, recorded_qwen2_5_1_5b.json, test_report.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only. To repeat the recording: a local Ollama server (recorded on 0.40.26) with `qwen2.5:0.5b-instruct`, `qwen2.5:1.5b` and `llama3.2`.

## Run

```
python report.py
python -m unittest -v
python record.py qwen2.5:0.5b-instruct qwen2.5:1.5b llama3.2:latest
```

## Expected output

`expected_output.txt`: qwen2.5 1.5b labels all 16 messages correctly one by one and between 12 and 16 of them in batches, depending on the order.

## Tests

Five tests: the parsers, the orders, and the recorded counts of the three models. No model is called.

## Limitations

- Sixteen synthetic messages, three small models, temperature 0, one run each; not a benchmark.
- Batches of eight only.
- `record.py` overwrites the recorded files; keep a copy.
