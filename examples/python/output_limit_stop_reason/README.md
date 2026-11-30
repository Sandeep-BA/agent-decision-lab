# An Output Token Limit Cuts JSON Mid-Object: Detect the Stop Reason Before You Parse

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/llm/llm_output_limit_truncated_structured_output.html.

`example.py` reads the stop reason from response-shaped dictionaries for OpenAI Chat Completions, OpenAI Responses, Anthropic Messages, Gemini and Ollama, and decides whether to parse, retry with a larger budget, split the task or fail. `naive_repair` shows why closing brackets on cut-off JSON is unsafe. `probe_ollama.py` asks a local model for JSON with a 40-token and a 600-token budget; `measured-ollama.json` is a recorded run.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). The model and tests use only the standard library. `probe_ollama.py` needs a local Ollama (recorded with 0.40.18) and `ollama pull qwen2.5:0.5b-instruct`.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
python probe_ollama.py > measured-ollama.json   # optional, needs Ollama
```

## Expected output

`expected.json` holds the decision for each fixture. The recorded probe shows `length` with unparseable text at 40 tokens and `stop` with valid JSON at 600 tokens, on both the native and the OpenAI-compatible endpoint. Field names were checked against openai 3.60.0, anthropic 2.14.0 and google-genai 3.6.1 on 2026-11-30.

## Limitations

Fixtures are response-shaped dictionaries, not recorded provider responses, except the Ollama text. The probe is one prompt on one small local model; it shows the shape of the failure, not a rate. No hosted provider was called. All data is synthetic. Views are my own and do not represent any employer, past or present.
