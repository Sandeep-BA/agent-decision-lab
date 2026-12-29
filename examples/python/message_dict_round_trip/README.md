# message_dict_round_trip

**Author: Sandeep Belgavi**

Companion to the guide *LangChain Core 1.9.8 Stops Losing Token Counts in Saved Messages* on aicassindra.com
(https://aicassindra.com/blogs/agents/langchain_core_1_9_8_message_dict_fields.html).

`probe.py` dumps messages to JSON, converts them back with `convert_to_messages`, and records which fields changed. Two recorded versions are included. `repair.py` moves usage that was saved in the wrong place back into its field.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: probe.py, repair.py, measured_1.9.7.json, measured_1.9.8.json, test_measured.py, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer (recorded with 3.13) and the packages in requirements.txt. For a comparison, a second environment with langchain-core 1.9.7.

## Run

```
python -m unittest -v
pip install -r requirements.txt
python probe.py
```

## Expected output

The two recorded files: a conversation with 300 tokens counts 0 after the conversion in 1.9.7 and 300 in 1.9.8.

## Tests

Five tests: the token counter, the round trip, partial usage, messages saved with the old layout, and `repair.py`.

## Limitations

- No model and no graph framework is run.
- The repair handles usage only; look at your own saved data before you change it.
- Keep a backup of the stored messages.
