# bounded_decompression

**Author: Sandeep Belgavi**

Companion to the guide *MLflow 3.18.1 Caps Decompressed Trace Uploads: Bound Inflation Before You Parse* on aicassindra.com
(https://aicassindra.com/blogs/security/mlflow_3_18_1_decompressed_body_cap.html).

`bounded_inflate.py` decodes a gzip, zlib or raw-deflate request body three ways and records what each does with synthetic telemetry bodies: `one_shot` (`gzip.decompress` / `zlib.decompress`), `bounded` (`zlib.decompressobj` with `max_length = limit + 1`, one budget shared by all gzip members, and an end-of-stream check) and `per_member` (the same cap given afresh to every gzip member). The bounded decoder follows the approach described in MLflow pull request 28060; the code is an original rewrite, not MLflow code.

Files: bounded_inflate.py, test_bounded_inflate.py, recorded_run.json, requirements.txt, .env.example.

## Prerequisites

Python 3.11 or newer; recorded with Python 3.13.5 on Windows 11. Standard library only. No network access, no MLflow installation.

## Run

```
python bounded_inflate.py recorded_run.json
python -m unittest -v
```

## Expected results

With a 1 MiB limit (`recorded_run.json`):

| Fixture | Compressed | Bounded | Per-member cap | One-shot |
| --- | --- | --- | --- | --- |
| normal_trace_batch | 663 B | accepted 161,999 B | accepted | accepted |
| zero_bomb_64MiB | 65,250 B | rejected 413, 2.1 MiB peak | rejected 413 | accepted 67,108,864 B, 141.4 MiB peak |
| forty_members_900KiB | 37,120 B | rejected 413, 2.0 MiB peak | accepted 36,864,000 B, 70.3 MiB peak | accepted, 70.4 MiB peak |
| truncated_gzip | 651 B | rejected 400 | rejected 400 | rejected 400 |

Peak figures are Python allocations measured with `tracemalloc` and vary slightly by Python version and platform; the accept/reject decisions do not.

## Tests

Seven tests: the recorded decisions for every fixture, a body exactly at the limit accepted and one byte over rejected, the shared budget across gzip members versus the per-member bug, refusal of negative limits (zlib treats `max_length=0` as unlimited), zlib-wrapped and raw deflate, truncated and unsupported encodings as bad requests, and the limit on uncompressed bodies.

## Limitations

- The decoder bounds memory for one request. Concurrency limits and per-tenant limits are separate and not modelled.
- It does not run MLflow or an HTTP server; wire it into your framework where `Content-Encoding` is honoured.
- Memory numbers are Python allocations on one machine, not a server benchmark.
- Nested compression, such as an archive inside a compressed body, needs its own limits when unpacked.
