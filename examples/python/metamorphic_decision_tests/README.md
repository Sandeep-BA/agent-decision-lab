# Test Agent Decisions Without an Exact Oracle: Metamorphic Relations for Paraphrases, Irrelevant Details and Thresholds

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Test Agent Decisions Without an Exact Oracle: Metamorphic Relations for Paraphrases, Irrelevant Details and Thresholds* (https://aicassindra.com/blogs/system_design/agent_metamorphic_decision_tests.html).

`metamorphic.py` tests a refund agent without labelled outputs. The agent is a deterministic stand-in (an extractor that reads amount, days and damage from a message, then the store policy), with four planted extraction flaws you can switch on. Five metamorphic relations generate follow-up messages: paraphrase, an irrelevant sentence, an amount over the inspection threshold, delivery one day earlier, and removing a negation.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: the clean extractor passes all five relations; the thousands-separator flaw fails the threshold relation in 8 of 8 checks; the negation flaw passes both invariance relations and fails only the negation relation; the last-number flaw fails the irrelevant-sentence relation 9 times; the first-number-as-days flaw fails 16 of 16 paraphrase checks and leaves the threshold relation with 0 checks.

## Limitations

The flaws are planted and deterministic; real models fail less tidily and not always consistently. Against a real model, repeat each input and compare disagreement with the model's own variation. No model is called. All data is synthetic. Views are my own and do not represent any employer, past or present.
