# remote_write_shard_keys

**Author: Sandeep Belgavi**

Companion to the guide *Prometheus 3.17.0 shard_by_labels: Remote-Write Batches That Keep a Target Together* on aicassindra.com
(https://aicassindra.com/blogs/observability/prometheus_3_17_remote_write_shard_by_labels.html).

`shard_keys.py` models how Prometheus 3.17 remote write assigns series to shards, by series reference and with the experimental `queue_config.shard_by_labels`. It follows the rules described in prometheus/prometheus pull request 20687: a label group starts at its hash, fills buckets of `max_samples_per_send` series, rolls over to the next bucket, and the shard is the bucket modulo the shard count. Series with none of the labels fall back to the reference.

Files: shard_keys.py, test_shard_keys.py, expected_output.json.

## Prerequisites

Python 3.11 or newer; tested with Python 3.13 on Windows. Standard library only. Nothing is sent anywhere.

## Run

```
python shard_keys.py
python -m unittest -v
```

## Expected results

The synthetic fixture has 40 targets (38 with 300 series, one with 5,000, one with 12,000), 16 shards and `max_samples_per_send` 2,000. Sharding by reference gives 1,775 series on every shard, 40 targets per shard, and spreads the 12,000-series target over all 16 shards. `shard_by_labels: [job, instance]` gives 300 to 3,200 series per shard, a median of 3 targets per shard, and puts the large target on 6 consecutive shards in full buckets of 2,000.

## Tests

Six tests: the recorded output, a small target staying on one shard, a large target striping into six full consecutive buckets, the fallback for a series without the labels, grouping by the labels that are present, and one shard per series.

## Limitations

- BLAKE2 stands in for Prometheus's label hash, so actual shard numbers differ from a real Prometheus.
- The fixture numbers series references in order, which makes reference sharding perfectly even; real references are less regular.
- The model counts assignments. It does not measure Remote Write 2.0 payload size, compression or throughput. The payload reductions quoted in the guide are the pull request's own benchmark results.
- Resharding, series churn and `SeriesReset` cleanup are not modelled.
