# Compaction Summary Guard

Author: **Sandeep Belgavi**.

Original teaching example, companion to *ADK Java 1.16 Skips Compaction When the Summary Is Unusable* (https://aicassindra.com/blogs/adk_java/adk_java_1_16_unusable_summary_compaction.html).

`example.py` restates, with plain dictionaries, the rule ADK Java 1.16.0 added to `LlmEventSummarizer`: accept a summary only if its finish reason is STOP, FINISH_REASON_UNSPECIFIED or absent, and it has at least one visible, non-blank, non-thought text part. When the rule fails, the history stays in the model's view. An optional application check also requires named facts to appear in the summary.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13). Standard library only. No model is called; responses are synthetic and mirror the shapes in ADK Java's tests.

## Commands

From this directory:

```text
python example.py           # decision for each response in fixtures.json
python example.py --write   # refresh expected.json
python -m unittest -v test_example.py
```

## Expected output

Complete summaries with STOP, an unspecified or an absent finish reason are compacted. MAX_TOKENS, SAFETY, OTHER, a custom reason, thought-only, blank, empty and tool-call-only responses keep the history. A well-formed summary that omits the refund is rejected by the required-facts check.

## Limitations

This is not ADK code and does not call ADK. The required-facts check is a simple substring test; it shows where an application check belongs, not how to judge summary accuracy in general. All data is synthetic. Views are my own and do not represent any employer, past or present.

## Configuration

`.env.example` documents the settings; this example needs none.
