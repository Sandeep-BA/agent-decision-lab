# Audit Saved ADK Evaluation Summaries Against Their Individual Runs

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Audit Saved ADK Evaluation Summaries Against Their Individual Runs* (https://aicassindra.com/blogs/agents/adk_eval_multi_run_summary_audit.html).

`audit.py` reads an ADK `.evalset_result.json`, groups the per-run `eval_case_results` by `eval_id`, recomputes run counts and pass rate with the counting rules of google/adk-python commit 287c0b0e65 (14 November 2026, main branch), and compares them with the saved `multi_run_case_summaries`. The ADK local results manager writes these files with `model_dump_json()`, so keys are snake_case; `load()` also accepts camelCase keys and older double-encoded files. It also checks `repetition_index` values, shared session ids, the crash allowance and summaries without runs. `make_fixture.py` writes the synthetic help-desk fixture.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install. ADK is not imported; the audit reads saved JSON.

## Commands

From this directory:

```text
python make_fixture.py
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`. `refund_policy` is clean. `return_window` saved 4 passed runs; one run has a judge metric NOT_EVALUATED, which ADK counts as undecided, so the recomputed values are 3 passed, 1 not evaluated, pass rate 0.75. `gift_card` has repetition indices 1 and 2 twice (7 runs, summary from 5). `order_status` has 2 crashed runs against `max_crashed_runs` 1 but is not FAILED. `address_change` has 4 runs without `repetition_index` and no summary. `example.py` exits with status 1 when there are findings.

## Limitations

Field names follow one main-branch commit before a tagged release; check them against the ADK version that wrote your files. Metric aggregation methods and cross-run criteria are not recomputed, only run counts and the crash rule. All data is synthetic. Views are my own and do not represent any employer, past or present.
