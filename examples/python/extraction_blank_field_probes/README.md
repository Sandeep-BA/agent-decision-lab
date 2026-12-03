# Score Document Extraction for Invented Values: Blank-Field Probes and Per-Field Acceptance

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/agents/extraction_eval_invented_values_blank_probes.html.

`score.py` generates 40 synthetic Belgavi's Book Store order forms, adds 32 blank-field probes (one field removed, cycling through the fields), and scores two stand-in extractors per field as correct, wrong, missed, abstained or invented. A field is accepted only when accuracy on present values, the invention rate on blanks and a minimum number of blank cases all pass.

Prerequisites: CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). Standard library only; `requirements.txt` is intentionally empty. `.env.example` documents that nothing is read from the environment. No network, no credentials and no model call.

From this directory:

```text
python score.py
python -m unittest -v test_score.py
```

Expected output: `expected.json`. The eager extractor scores 92.1 percent flat accuracy and 100 percent on present values, yet invents every blank quantity, return reason and phone number, so three fields are rejected; the careful extractor passes every field.

Limitations: the extractors are deterministic stand-ins, not models, and the probe counts are sized for readability. Plug a real extractor into `extract(doc)` and use a few hundred probes per field before treating zero inventions as evidence. Views are my own and do not represent any employer, past or present.
