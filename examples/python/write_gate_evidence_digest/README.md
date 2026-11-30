# A Write Gate Is Only as Good as the Evidence It Reads: Build the Digest From the System of Record and Test It

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Write Gate Is Only as Good as the Evidence It Reads: Build the Digest From the System of Record and Test It* (https://aicassindra.com/blogs/system_design/agent_write_gate_evidence_digest.html).

`model.py` is a seeded model of a pre-write gate for refunds that decides from an evidence digest with four fields (customer verified, order status, days since delivery, prior refund) and an amount limit, a missing-evidence policy (reject, escalate or allow), a per-field drop rate, an agent that sometimes proposes forbidden refunds, and an optional commit-boundary check after the run. The interactive lab on aicassindra.com runs the same model in the browser.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: with 400 requests and seed 14, a full digest writes 143 refunds and no forbidden one; with the status field missing, allowing missing evidence writes 9 forbidden refunds (all caught by the commit check), rejecting refuses all 143 valid requests, and escalating sends 185 requests to a person; with 15 percent random drops, rejecting refuses 67 valid requests and allowing writes 2 forbidden refunds.

## Limitations

Four fields, one limit and random drops; real digests lose fields by position and length. Not the gates, models or numbers of arXiv 2611.14581. All data is synthetic. Views are my own and do not represent any employer, past or present.
