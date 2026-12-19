# stream_accumulation_cost

**Author: Sandeep Belgavi**

Companion to the guide *openai-python 3.74.1 Drains a Stream With a Third of the Python Calls* on aicassindra.com
(https://aicassindra.com/blogs/llm/openai_python_3_74_1_stream_drain_cost.html).

`stream_cost.py` replays a synthetic Responses API event stream through an in-process transport and reads it three ways: drain to the final response, iterate every event, and read the raw stream. It reports Python function calls per delta, which do not depend on machine speed, or wall times.

Files: stream_cost.py, test_stream_cost.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13 on Windows 11 with openai 3.74.0 and 3.74.1. No provider is called and no key is needed.

## Run

```
python -m pip install -r requirements.txt
python stream_cost.py --calls 8000
python stream_cost.py --sizes 1000,4000,16000
python -m pip install openai==3.74.0
python stream_cost.py --calls 8000
python -m unittest -v
```

## Expected output

```
openai 3.74.0 deltas 8000
drain    python_calls=3719459 per_delta=465 construct_type=80068
iterate  python_calls=3719460 per_delta=465 construct_type=80068
raw      python_calls=948021 per_delta=119 construct_type=8007
openai 3.74.1 deltas 8000
drain    python_calls=1148959 per_delta=144 construct_type=8060
iterate  python_calls=2084960 per_delta=261 construct_type=80060
raw      python_calls=1123243 per_delta=140 construct_type=8007
```

## Tests

Four tests, passing on both versions: all readers return the same text, call counts grow linearly with events, the nested construction count for the installed version, and the copied-character formula.

## Limitations

- The transport is synthetic, so network waits, TLS and gzip are absent.
- A call count is a proxy: on the raw path 3.74.1 makes more calls and was still faster.
- Only text deltas of five characters are used.
