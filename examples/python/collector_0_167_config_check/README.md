# collector_0_167_config_check

**Author: Sandeep Belgavi**

Companion to the guide *OpenTelemetry Collector 0.167.0: The Batch Processor Is Deprecated, and Three Changes to Check* on aicassindra.com
(https://aicassindra.com/blogs/observability/otel_collector_0_167_batch_processor_deprecation.html).

`collector_check.py` reads a collector configuration (as JSON) and the version you are upgrading from, and reports:

- `BATCH_PROCESSOR_DEPRECATED`: a pipeline still uses the `batch` processor;
- `DOUBLE_BATCHING`: the batch processor and `sending_queue.batch` are both enabled;
- `QUEUE_HOLDS_LESS_AFTER_MIGRATION`: a request-sized `queue_size` holds much less data once batching moves behind the queue;
- `SERVER_CA_FILE_WITHOUT_CLIENT_CA`: a server TLS block sets `ca_file` or `ca_pem` without `client_ca_file`, which 0.167.0 rejects;
- `PERSISTENT_QUEUE_STARTS_EMPTY`: a persistent sending queue upgraded from before 0.130.0, whose legacy metadata 0.167.0 no longer migrates.

The rules encode the 0.167.0 changelog and the OpenTelemetry blog post of November 11, 2026 on the batch processor deprecation. They are an original checker, not the collector's own validation. `recorded_otelcol.txt` holds what the official `otelcol` 0.166.0 and 0.167.0 Windows binaries (checked against their published SHA-256 files) did with the fixtures.

Files: collector_check.py, test_collector_check.py, fixtures/, recorded_otelcol.txt, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.11 or newer; recorded with Python 3.13.5 on Windows 11. Standard library only. To repeat the binary checks, download `otelcol` 0.166.0 and 0.167.0 from the opentelemetry-collector-releases page and verify their checksums.

## Run

```
python collector_check.py fixtures/bookstore_collector.json 0.166.0
python collector_check.py fixtures/bookstore_collector_migrated.json 0.166.0
python -m unittest -v
otelcol validate --config=fixtures/article_migrated.yaml
```

The checker exits 1 when it reports findings and 0 when the configuration is clean.

## Expected results

The original configuration gives three findings: the deprecated processor, the queue capacity change (about 8,192,000 items behind the processor versus about 100,000 after migration, assuming 100 items per incoming request) and the server `ca_file`. The migrated configuration gives none. `expected_output.txt` holds the full text.

Recorded binary results: `otelcol` 0.167.0 `validate` fails on the original configuration with the TLS error and passes with `--feature-gates=-pkg.configtls.ValidateServerCAFile`; both versions pass the migrated configuration; 0.167.0 logs "The batch processor is deprecated" at startup; `fixtures/article_migrated.yaml`, the snippet in the guide, validates on 0.167.0.

## Tests

Seven tests: the original and migrated fixtures, the capacity estimate, double batching, `ca_pem` and the `client_ca_file` fix, the persistent-queue version boundary, and consistency with the recorded binary output.

## Limitations

- JSON input only; convert YAML first. Only the components in the fixtures are understood.
- The capacity estimate is arithmetic on an assumed request size, not a load test.
- Renaming `ca_file` to `client_ca_file` turns on mutual TLS; the checker cannot know whether that is what you intended.
