# absence_claims

**Author: Sandeep Belgavi**

Companion to the guide *No Results Is Not No: Absence Claims From Incomplete Tool Results* on aicassindra.com
(https://aicassindra.com/blogs/agents/agent_absence_claims_incomplete_results.html).

`guard.py` decides whether a tool result can support the sentence "there is no refund for this case": it needs a complete result over the scope the question asked about, or the answer stays unsettled. `ollama_probe.py` asks two small local models the question with an incomplete page; both answered NO every time, also when the result said that a case not listed may still have a refund.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: guard.py, ollama_probe.py, measured_ollama.json, test_guard.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only. To repeat the probe: a local Ollama server (recorded on 0.40.26) with `qwen2.5:1.5b` and `llama3.2`.

## Run

```
python guard.py
python -m unittest -v
python ollama_probe.py my_measured.json
```

## Expected output

`expected_output.txt`: seven questions with their verdict, the reason, and whether the word "no" may be released.

## Tests

Seven tests: a first page never supports "no", a silent tool counts as incomplete, all pages settle the question both ways, page budget, wrong scope, the release gate, and the recorded model answers.

## Limitations

- Five synthetic cases per model and variant at temperature 0. That demonstrates the failure; it is not an error rate and says nothing about other models.
- The guard trusts the `complete` flag. A tool that sets it wrongly defeats the guard.
- The claim must arrive as a structured field. Finding a negative claim in free text is not covered.
