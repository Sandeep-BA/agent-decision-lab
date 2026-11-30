# When an AI Helps Build a Proof, Record Who Contributed What and Which Checks Are Still Open

Author: **Sandeep Belgavi**.

Original teaching example, companion to *When an AI Helps Build a Proof, Record Who Contributed What and Which Checks Are Still Open* (https://aicassindra.com/blogs/ai/ai_research_contribution_open_checks_ledger.html).

`ledger.py` keeps a claim ledger for an AI-assisted analysis: contributors with a kind (person, model, reviewer), claims with dependencies and artefacts, checks and objections. Checks and objections close only with accepted evidence (rerun, test, independent derivation, reviewer sign-off); a narrative is recorded but never closes anything, and a model cannot sign off.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install for `example.py` and the tests.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: in the synthetic returns analysis C1 and C2 are supported, C3 (the causal claim) is a candidate with an open check and an open objection; the assistant's narrative attempts to close a check and an objection are refused and logged.

## Limitations

A teaching ledger, not a provenance system; artefact references are strings and are not fetched or hashed. All data is synthetic. Views are my own and do not represent any employer, past or present.
