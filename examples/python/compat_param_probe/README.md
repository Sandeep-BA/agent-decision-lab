# An OpenAI-Compatible Endpoint Can Accept a Parameter and Ignore It: Probe Before You Switch

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/llm/openai_compatible_endpoint_ignored_parameters.html

Probes for eleven chat-completions parameters against an OpenAI-compatible endpoint. Each probe sends a request whose response would visibly differ if the parameter were honoured and returns honoured, ignored, rejected or inconclusive. Results carry the server version and whether they came from a live server.

## Prerequisites

Python 3.11 or later. Standard library only; `requirements.txt` is empty on purpose.

## Commands

```text
python demo.py
python demo.py --live http://127.0.0.1:11434/v1 qwen2.5:1.5b "Ollama 0.40.18"
python -m unittest discover -v
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

All data is synthetic (Belgavi's Book Store help-desk cases and services). `recorded-run.json` holds the matrix from a live run against Ollama 0.40.18 with qwen2.5:1.5b on December 7, 2026: tool_choice (required, none, named), n and max_completion_tokens ignored; stop, max_tokens, json_schema and logprobs honoured; seed inconclusive; unknown fields accepted silently. The tests use two fake servers and the recording; they do not contact a server. `recorded-output.json` is the output of `python demo.py` on December 7, 2026.

## Limitations

One request per probe, so model randomness can mislead; repeat a probe before relying on a verdict. Results are per server version and model. Only probe servers you are allowed to call.

Views are my own and do not represent any employer, past or present.
