# default_system_prompt

**Author: Sandeep Belgavi**

Companion to the guide *No System Message Does Not Mean No System Prompt: Check the Template* on aicassindra.com
(https://aicassindra.com/blogs/llm/default_system_prompt_model_template.html).

`ollama_probe.py` sends one fixed user message in nine ways and records the prompt token count that the server reports. `prompt_check.py` reads the recorded run, says whether a default system prompt was added, and contains a message builder that always sends exactly one system message.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: prompt_check.py, ollama_probe.py, measured_ollama.json, test_prompt_check.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only. To repeat the probe: a local Ollama server (recorded on 0.40.26) with `qwen2.5:1.5b`, `qwen2.5:0.5b-instruct` and `llama3.2`.

## Run

```
python prompt_check.py
python -m unittest -v
python ollama_probe.py my_measured.json
```

## Expected output

`expected_output.txt`: 38 tokens without a system message and 17 with an empty one for both Qwen2.5 models, 34 in both cases for Llama 3.2.

## Tests

Four tests: the recorded difference, the late system message, equal counts, and the builder. No model is called.

## Limitations

- Three small models on one server version.
- Counts show that text was added and how much, not which text.
- The recorded answers are single runs at temperature 0. Statements of a small model about its maker are often wrong and are kept only as recorded output.
