# deny_list_universe

**Author: Sandeep Belgavi**

Companion to the guide *Not-Equal Filters Built From a Document ID Universe Can Hide an Insert in Flight* on aicassindra.com
(https://aicassindra.com/blogs/databases/not_equal_filters_inflight_inserts.html).

`shard.py` is a small Python model of one index shard, not code from any database. It keeps a doc ID counter, a dictionary of rows, a value index and a universe set. An insert takes its doc ID, which enters the universe, before it writes its row, and the model can pause between the two. A not-equal search walks the universe minus the posting list and drops IDs it finds no row for.

- `prune_all` drops every such ID, so a search inside the insert window removes the new ID for good.
- `watermark` drops only IDs below the doc ID count recorded when the universe was built (at load). Later IDs are kept and looked up on every search.

The fixture is a help-desk index for Belgavi's Book Store: 1,000 cases, half open, and a new open case `CASE-5120` that takes doc ID 1,000.

Files: shard.py, test_shard.py, expected_output.json.

## Prerequisites

Python 3.11 or newer; tested with CPython 3.13 on Windows. Standard library only.

## Run

```
python shard.py
python -m unittest -v
```

## Expected results

| Policy | Search inside the insert window | Three later `status != closed` searches find CASE-5120 | After reload |
| --- | --- | --- | --- |
| prune_all | yes | no, no, no | yes |
| prune_all | no | yes, yes, yes | yes |
| watermark | yes | yes, yes, yes | yes |
| watermark | no | yes, yes, yes | yes |

An equal filter (`status = open`) finds the case in every row, because it reads the posting list and never consults the universe. Under the watermark, a write that fails after taking its ID leaves results correct (500 open cases every search) and costs one extra lookup per search.

## Tests

Seven tests: the recorded output, the bug under `prune_all`, the fix under `watermark`, recovery by reload, the count check (total minus equal minus not-equal) detecting exactly one lost ID, the failed-write lookup cost, and pruning of dead IDs below the watermark.

## Limitations

- Single-threaded and in memory; the "insert in flight" is an explicit pause, not a real concurrent write.
- Plain Python sets stand in for compressed bitmaps, and the universe holds only allocated IDs; there is no pre-filled ceiling or batched pruning.
- The model shows the mechanism. It is not a test of any particular database version.
