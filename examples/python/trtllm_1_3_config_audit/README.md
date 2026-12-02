# TensorRT-LLM 1.3.0, 20 November 2026: CLI Flags Now Beat YAML, KV Transfers Time Out After 60 Seconds and Telemetry Is On

Author: **Sandeep Belgavi**.

Original teaching example, companion to *TensorRT-LLM 1.3.0, 20 November 2026: CLI Flags Now Beat YAML, KV Transfers Time Out After 60 Seconds and Telemetry Is On* (https://aicassindra.com/blogs/gpu/tensorrt_llm_1_3_upgrade_defaults_audit.html).

`audit.py` reads a plain JSON description of how a TensorRT-LLM 1.2 service is launched and called, and lists what changes when it moves to 1.3.0: options whose effective value flips because explicit CLI flags now take precedence over the YAML config, a disaggregated deployment with no `kv_transfer_timeout_ms` (1.3 defaults to 60 seconds, with no timeout before), `internal_request_auth_key` set on some workers but not others (mixed configurations fail KV transfers), usage telemetry with no opt-out, clients that send per-request chat templates, ask for more than 100 logprobs or scrape `/perf_metrics`. `fixtures/before_upgrade.json` describes a synthetic catalogue-search assistant at Belgavi's Book Store; `fixtures/after_fixes.json` is the same deployment after the actions. Every rule cites the v1.3.0 tag; TensorRT-LLM itself is not imported or run.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install. No GPU, model or credentials are needed; the fixtures record only whether an auth key is set, never a key.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: before the fixes, `max_batch_size` is 16 under 1.2 and 64 under 1.3, and the audit reports 7 findings, 5 of them blocking (mixed auth keys, per-request chat templates, the CLI-over-YAML flip, the 60-second KV timeout against a 95-second wait already seen, logprobs=200), plus `/perf_metrics` and telemetry. After the fixes the effective values match under both versions and there are no findings.

## Limitations

Only top-level options are merged; nested YAML sections and model-specific defaults are not modelled. The audit checks the release-note items listed above, not the whole 1.3.0 list (for example the removed TensorRT backend and samplers). It does not read real launch scripts. All data is synthetic. Views are my own and do not represent any employer, past or present.
