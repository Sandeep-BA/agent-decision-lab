# Let Structured Outputs Abstain When No Classification Label Fits

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Let Structured Outputs Abstain When No Classification Label Fits* (https://aicassindra.com/blogs/llm/enum_constrained_output_no_fitting_label.html).

`example.py` sends 12 in-domain and 12 off-topic synthetic help-desk messages to local models through Ollama with a JSON Schema `format` whose `label` is an enum, with and without a `none_of_these` value and in different label orders, then counts correct, abstained and forced labels. By default it summarises the recorded run in `recorded/ollama-0.40.18.json`.

## Prerequisites

CPython 3.11 or newer. Offline mode needs nothing else. Live mode needs a local Ollama server (recorded with 0.40.18) with `qwen2.5:0.5b-instruct` and `qwen2.5:1.5b` pulled. Copy `.env.example` if your server is not on the default address. No hosted provider is called.

## Commands

From this directory:

```text
python example.py            # summarise the recorded run
python example.py --live     # run against local Ollama, writes recorded/live.json
python -m unittest -v test_example.py
RUN_OLLAMA=1 python -m unittest -v test_example.py   # adds a live smoke test
```

## Expected output

From the recording: with four labels, both models put all 12 off-topic messages into a queue. With `none_of_these`, the 1.5b model abstained on 4 to 6 of them depending on label order, and in-domain accuracy moved between 6 and 10 of 12 with the order alone. The 0.5b model never abstained.

## Limitations

Two small local models, 24 synthetic messages, temperature 0 and one seed. Larger models score differently; the method, not the scores, is the point. Live results can differ across Ollama versions. All data is synthetic. Views are my own and do not represent any employer, past or present.

## Configuration

The accompanying `.env.example` documents optional settings. Offline tests need no secrets.
