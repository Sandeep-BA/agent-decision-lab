# session_compaction_eviction

**Author: Sandeep Belgavi**

Companion to the guide *OpenAI Agents 0.30: Manual Compaction No Longer Sends Evicted Items* on aicassindra.com
(https://aicassindra.com/blogs/agents/openai_agents_0_30_compaction_evicted_history.html).

`probe.py` wraps a session store that keeps only its last four items in `OpenAIResponsesCompactionSession` and records what a compaction request contains. The client and the model are stand-ins inside the process; no OpenAI call is made.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: probe.py, measured_0.29.0.json, measured_0.30.0.json, test_measured.py, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer (recorded with 3.13) and openai-agents 0.30.0. For the comparison, a second environment with 0.29.0.

## Run

```
python -m unittest -v
pip install -r requirements.txt
python probe.py
```

## Expected output

The two recorded files: a direct `run_compaction()` call sent eight items in 0.29.0, four of them already evicted, and the four stored items in 0.30.0. Automatic compaction after `Runner.run()` sent four in both. If the store masks text while saving, 0.29.0 sent the unmasked text and 0.30.0 sent no request.

## Tests

Five tests read the recorded runs: the direct call in both versions, the automatic path, a store that masks text, and the response ID path.

## Limitations

- Stand-ins record requests; the real compaction result was not tested.
- One store with a simple retention rule.
- With `previous_response_id` the request contains no items, so the probe cannot show what a server would still hold.
