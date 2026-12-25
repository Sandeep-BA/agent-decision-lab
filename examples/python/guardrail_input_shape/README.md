# guardrail_input_shape

**Author: Sandeep Belgavi**

Companion to the guide *OpenAI Agents SDK 0.30: One Input Shape for Initial Guardrails in run and run_streamed* on aicassindra.com
(https://aicassindra.com/blogs/agents/openai_agents_0_30_guardrail_input_format.html).

`probe.py` runs one agent with an input guardrail through `Runner.run` and `Runner.run_streamed` and records the Python type the guardrail receives. On 0.29.0, and on 0.30.0 with the default, the guardrail gets a `str` from `run` and a list of input items from `run_streamed`, so a substring check for `REFUND-ALL` catches CASE-1207's message on one path and misses it on the other. The guardrail blocks (`run_in_parallel=False`) and always trips, so no model request is ever sent; tracing export is disabled. 0.30.0 adds `RunConfig.input_guardrail_input_format` (`"preserve"` or `"input_items"`) to make the shape the same on both paths. `text_of.py` is a version-independent helper that extracts user text from either shape.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: probe.py, text_of.py, measured_0.29.0.json, measured_0.30.0.json, test_guardrail_input_shape.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer and openai-agents 0.30.0 (requirements.txt). To reproduce the 0.29.0 file, install openai-agents==0.29.0 in a second virtual environment. No API key is needed: the probe sets a placeholder key and a local unreachable base URL and never calls a model service.

## Run

```
pip install -r requirements.txt
python probe.py my_measured.json
python -m unittest -v
```

## Expected output

See `expected_output.txt`: the naive check finds the marker on one path only; `text_of` finds it on every path.

## Tests

Four tests: `text_of` on every shape, the 0.29.0 default differing between the two runners, both 0.30.0 formats, and a live probe run when the SDK is installed.

## Limitations

- Only the initial input guardrail on the first turn is probed. Output guardrails, tool guardrails and handoffs are not.
- The guardrail always trips before any model call, so nothing here measures guardrail latency or model behaviour.
- Recorded on openai-agents 0.29.0 and 0.30.0 with openai 3.76.1; later releases may change the defaults.
