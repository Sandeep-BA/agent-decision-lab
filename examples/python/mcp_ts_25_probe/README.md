# mcp_ts_25_probe

**Author: Sandeep Belgavi**

Companion to the guide *MCP TypeScript SDK 2.5.0: Opt-In OpenTelemetry, Trace Context in _meta and a Text Block for
structuredContent* on aicassindra.com (https://aicassindra.com/blogs/mcp/mcp_typescript_sdk_2_5_opentelemetry_meta.html).

Two parts:

- `probe/`: a Node probe that connects an MCP client and server over the SDK's in-memory transport, calls a synthetic
  Belgavi's Book Store tool (`return_status` for CASE-4102) that returns only `structuredContent`, and a second tool
  that returns `content: []` explicitly. With the `otel` argument it registers an in-memory OpenTelemetry tracer and
  turns on `openTelemetry: true` for both sides, then records the `_meta` the server saw and every span.
- `check_probe.py`: reads probe results and reports the text-block fallback, whether an explicit empty list stayed
  empty, whether the server saw a valid W3C `traceparent`, and whether client and server spans of each `tools/call`
  share one trace. `recorded/` holds the results from December 9, 2026 for 2.4.0 and 2.5.0.

## Prerequisites

- Python 3.11 or newer, standard library only, for `check_probe.py` and its tests.
- To rerun the probe: Node.js 20 or newer (recorded with 22.17.0) and npm. Dependencies are pinned in
  `probe/package.json` and `probe/package-lock.json`. No network access is needed after install.

## Run

```
python check_probe.py
python -m unittest -v

cd probe
npm ci
node probe.mjs > ../my-result.json
node probe.mjs otel > ../my-result-otel.json
cd ..
python check_probe.py my-result.json my-result-otel.json
```

To compare with 2.4.0, set the three `@modelcontextprotocol/*` versions to `2.4.0` in `probe/package.json`, run
`npm install`, and drop the `otel` argument (2.4.0 has no `openTelemetry` option).

Expected (`expected_output.json`): 2.4.0 returns `content: []` for the structured-only tool; 2.5.0 returns one text
block equal to the JSON; an explicit `content: []` stays empty in both; with telemetry on, the server sees
`_meta.traceparent` and both tool calls have client and server spans in one trace. Trace ids differ on every run.

## Limitations

- In-memory transport only; HTTP transports and real collectors are not exercised.
- Span and attribute names are experimental in 2.5.0 and may change in a minor release; the checker matches on the
  `tools/call` prefix only.
- The probe checks behaviour, not performance; no timing is recorded.
