# Keep Agent Tool Reads Consistent by Pinning One Snapshot Version

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Keep Agent Tool Reads Consistent by Pinning One Snapshot Version* (https://aicassindra.com/blogs/system_design/agent_tool_reads_snapshot_version.html) and the lab *Agent read skew: tool reads across concurrent writes* (https://aicassindra.com/labs/system_design/agent_read_skew_snapshot.html).

`example.py` models an agent on a returns desk that reads the order, the refund ledger and the return shipment with separate tool calls while finance transactions that update all three keep committing. It compares four read designs (separate reads, validate-and-re-read with a budget, one snapshot for every read) with and without an atomic case-level version check on the write, and counts plans built on mixed versions, stale writes applied, writes rejected, cases sent to a person and tool reads. The model is a line-for-line port of the lab's JavaScript and uses integer arithmetic, so both produce identical numbers.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5). Standard library only; nothing to install. No database, model or service is contacted.

## Commands

From this directory:

```text
python example.py                  # metrics for every scenario in fixtures.json
python example.py --rows separate  # one JSON line per case for one scenario
python example.py --write          # refresh expected.json
python -m unittest -v test_example.py
```

## Expected output

`expected.json` holds the metrics for each scenario. With 200 cases, three tools 800 ms apart, 4 s of planning and 6 cross-record commits a minute: separate reads give 16 plans on mixed versions and 40 stale writes; a snapshot gives 0 mixed plans but 56 stale writes; adding the version check rejects all 56 changed cases. The busy preset (60 commits a minute) sends 151 cases to a person after two re-reads, and five tools 3 s apart give 120 mixed plans.

## Limitations

Every commit touches every record the agent reads; real systems mix single-record and multi-record writes. Commit gaps are synthetic and uniform, tool latency is fixed, and rejected writes are counted rather than re-planned. The version check is modelled as an atomic compare with the write; it is a requirement for your adapter, not a database API supplied here. All data is synthetic. Views are my own and do not represent any employer, past or present.

## Configuration

`.env.example` documents that the offline example needs no settings or secrets.
