# span_processor_isolation

**Author: Sandeep Belgavi**

Companion to the guide *OpenTelemetry Java 1.69.0: One Throwing Span Processor No Longer Fails the Request or Starves the Exporter* on aicassindra.com
(https://aicassindra.com/blogs/java/opentelemetry_java_1_69_span_processor_isolation.html).

`SpanProcessorProbe.java` registers two span processors on an `SdkTracerProvider`. The first stands in for an enrichment processor with a bug and throws `IllegalStateException` from `onStart` or `onEnd`. The second counts the callbacks it receives, standing in for the exporter. Five synthetic help-desk cases for Belgavi's Book Store (`CASE-4100` to `CASE-4104`) each start and end one span inside a `try` block. The probe prints how many handlers completed and what the counting processor saw. Nothing is exported over the network.

Files: SpanProcessorProbe.java, fetch_jars.sh, run.sh, test.sh, jars.sha1, expected_output.txt.

## Prerequisites

JDK 17 or newer (recorded with JDK 23.0.2 on Windows), `bash`, `curl` and `sha1sum` (Git Bash works on Windows). Dependencies are pinned in `fetch_jars.sh` and checked against `jars.sha1`: `opentelemetry-api`, `-common`, `-context`, `-sdk-common` and `-sdk-trace`, versions 1.68.0 and 1.69.0, from Maven Central.

## Run

```
./fetch_jars.sh
./run.sh 1.68.0 end
./run.sh 1.69.0 end
./run.sh 1.69.0 start
```

## Expected results

| Version | Enricher throws in | Handlers completed | Exporter onStart | Exporter onEnd | SDK warnings |
| --- | --- | --- | --- | --- | --- |
| 1.68.0 | `onStart` | 0 of 5 | 0 | 0 | 0 |
| 1.68.0 | `onEnd` | 0 of 5 | 5 | 0 | 0 |
| 1.69.0 | `onStart` | 5 of 5 | 5 | 5 | 5 |
| 1.69.0 | `onEnd` | 5 of 5 | 5 | 5 | 5 |

On 1.69.0 each failure is logged on stderr as `WARNING: SpanProcessor.onStart failed. Enable FINE logging for details.` (or `onEnd`).

## Tests

```
./test.sh
```

Downloads and checks the jars, runs all four version and mode pairs, and compares stdout plus the warning count with `expected_output.txt`. Prints `PASS: 4 of 4 runs match`.

## Limitations

- Only nonfatal exceptions are probed. Fatal errors (`VirtualMachineError`, `ThreadDeath`, `LinkageError`) are still rethrown by 1.69.0.
- The SDK logs through a throttling logger; with many more failures than five, the warning count will be lower than the failure count.
- `onEnding` is not probed.
