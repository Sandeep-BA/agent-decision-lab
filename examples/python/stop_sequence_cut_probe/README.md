# Stop Sequences Can Silently Cut Your Model's Answer Short

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Stop Sequences Can Silently Cut Your Model's Answer Short* (https://aicassindra.com/blogs/llm/stop_sequence_truncates_content.html).

`example.py` asks local models for two paragraphs and a fenced code block, with no stop sequence, with a code fence or a blank line as the stop sequence, and with a 20-token limit, through Ollama's native and OpenAI-compatible endpoints. It also contains `finish()`, an end-marker check that turns a silent cut into an error. By default it prints the recorded run.

## Prerequisites

CPython 3.11 or newer. Live mode needs a local Ollama server (recorded with 0.40.18) with `qwen2.5:0.5b-instruct` and `qwen2.5:1.5b`. Copy `.env.example` for a non-default address. No hosted provider is called.

## Commands

From this directory:

```text
python example.py
python example.py --live
python -m unittest -v test_example.py
```

## Expected output

From the recording: stop-sequence cuts returned 559 and 69 characters (0.5b) against 1,481 for the complete answer, and `done_reason` was `stop` in all three cases; only the token limit returned `length`. The OpenAI-compatible endpoint returned `finish_reason` `stop` for the complete and the cut answer alike.

## Limitations

Two small local models and one prompt. Hosted APIs were not called; their documented finish values are cited in the article. All data is synthetic. Views are my own and do not represent any employer, past or present.

## Configuration

The accompanying `.env.example` documents optional settings. Offline tests need no secrets.
