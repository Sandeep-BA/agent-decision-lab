# cdc_watermark_snapshot

**Author: Sandeep Belgavi**

Companion to the guide *Backfilling a Change Stream Without Pausing It: Watermark-Based Incremental Snapshots* on aicassindra.com
(https://aicassindra.com/blogs/streaming/cdc_incremental_snapshot_watermarks.html).

`cdc_snapshot.py` simulates a 12-row `book_orders` table, its transaction log and concurrent writers under a seeded scheduler, and backfills a downstream copy three ways: a naive reader that emits each chunk a moment after selecting it, the watermark reader from Algorithm 1 of the DBLog paper (arXiv 2010.12597), and the same watermark reader without the in-window eviction step.

Files: cdc_snapshot.py, test_cdc_snapshot.py, expected_output.json.

## Prerequisites

Python 3.11 or newer; tested with Python 3.13 on Windows. Standard library only. No database, Kafka or Debezium is involved.

## Run

```
python cdc_snapshot.py 7
python -m unittest -v
```

## Expected results

On seed 7, the naive reader ends with orders 7 and 12 holding older values than the source table, with two version regressions in its output. The watermark reader ends with an exact copy. Over seeds 0 to 499, the naive reader leaves a stale copy on 268 seeds, the watermark reader on none (and never emits an older version after a newer one), and the watermark reader without eviction on 266.

## Tests

Six tests: the recorded output, order 7 going stale under the naive reader, the watermark reader being exact with no version regressions on all 500 seeds, the eviction step being necessary, a delete committed inside a window staying deleted, and duplicates being allowed but never older.

## Limitations

- One table, one log and a single-threaded scheduler; real connectors also deal with restarts, schema changes, multiple tables and transaction boundaries.
- The select reads the table at one instant, as a single statement under read committed would; other isolation behaviour is not modelled.
- Version numbers make staleness easy to detect; a real pipeline needs ordering information such as log positions to do the same.
