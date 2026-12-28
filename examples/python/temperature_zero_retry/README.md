# temperature_zero_retry

**Author: Sandeep Belgavi**

Companion to the guide *Retry at Temperature Zero: The Same Invalid Answer Comes Back* on aicassindra.com
(https://aicassindra.com/blogs/llm/temperature_zero_retry_same_answer.html).

`record.py` asks three small local models for a JSON object for twelve messages at temperature 0. If the answer is invalid it tries four kinds of retry, up to three times each, and one call with a JSON schema. `report.py` summarises the recorded run.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: tasks.py, record.py, report.py, recorded.json, test_retry.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only. To repeat the recording: a local Ollama server (recorded on 0.40.26) with `qwen2.5:0.5b-instruct`, `qwen2.5:1.5b` and `llama3.2`.

## Run

```
python report.py
python -m unittest -v
python record.py qwen2.5:0.5b-instruct qwen2.5:1.5b llama3.2:latest
```

## Expected output

`expected_output.txt`: 25 of 36 first answers were invalid. The same request returned the identical text in 66 of 73 further attempts and one valid answer.

## Tests

Six tests: the validator, the recorded counts, equal results for a new seed, the copied example, and the two steps without a loop. No model is called.

## Limitations

- Twelve synthetic messages, three small models, one run each; not a benchmark.
- Hosted services may behave differently at temperature 0.
- `record.py` overwrites `recorded.json`; keep a copy.
