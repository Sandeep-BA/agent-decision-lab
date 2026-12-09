# pgjdbc_batch_probe

**Author: Sandeep Belgavi**

Companion to the guide *JDBC Batch Inserts Into PostgreSQL: What pgjdbc Sends, reWriteBatchedInserts and the Update
Counts You Lose* on aicassindra.com (https://aicassindra.com/blogs/java/pgjdbc_batch_insert_rewrite.html).

- `BatchProbe.java`: inserts 1,000 synthetic Belgavi's Book Store order lines in one JDBC batch, clean and with a
  duplicate primary key at row 500, with `reWriteBatchedInserts` off and on, auto-commit off and on. It prints the
  update counts, the `BatchUpdateException` entry and the rows left in the table.
- `TimeProbe.java`: times 20,000-row batches with the rewrite off and on (six rounds, first discarded).
- `segments.py`: a model of the driver's Sync segments (250 bytes estimated per statement, Sync before 64,000) and of
  the rewrite chunking, which predicts the committed prefix and the counts for any failing row.
- `recorded/`: probe output from pgjdbc 42.7.15, JDK 23 and PostgreSQL 18.4 on one Windows machine over loopback,
  December 9, 2026, including `prefix_check.txt` with failing rows 256, 600 and 900 that the model predicts.
- `get_jar.py`: downloads the driver from Maven Central and checks its `.sha1`.

## Prerequisites

- Python 3.11 or newer, standard library only, for `segments.py`, `get_jar.py` and the tests.
- To rerun the probes: JDK 17 or newer, network access to Maven Central once, and a DISPOSABLE PostgreSQL. The probes
  drop and create a table named `order_line`. Set `PGJDBC_URL` as in `.env.example`; it must already contain a `?`.

## Run

```
python segments.py
python -m unittest -v

python get_jar.py 42.7.15
PGJDBC_URL="jdbc:postgresql://127.0.0.1:5432/scratch?user=postgres" java -cp jars/postgresql-42.7.15.jar BatchProbe.java
PGJDBC_URL="jdbc:postgresql://127.0.0.1:5432/scratch?user=postgres" java -cp jars/postgresql-42.7.15.jar TimeProbe.java
```

| Rewrite | Auto-commit | Duplicate at row 500 | Rows left | Counts |
| --- | --- | --- | --- | --- |
| off | off | no | 1,000 | 1,000 x `1` |
| off | off, rollback | yes | 0 | 1,000 x `-3` |
| off | on | yes | 255 | 255 x `1`, 745 x `-3` |
| on | off | no | 1,000 | 1,000 x `-2` |
| on | off, rollback | yes | 0 | 1,000 x `-3` |
| on | on | yes | 0 | 1,000 x `-3` |

Recorded loopback timings (milliseconds, 20,000 rows): rewrite off 208, 172, 225, 227, 237; rewrite on 147, 153, 151,
154, 186. These are one local measurement, not a benchmark.

## Limitations

- The 250 and 64,000 constants are internals of this driver version, and statements with `RETURNING` are estimated
  differently. Never build application logic on the committed prefix; keep auto-commit off for batches.
- The model encodes the measured counts for auto-commit off (all `-3` after a failure); other drivers and versions can differ.
- Timings depend on the machine, network, row width, indexes and triggers. Measure your own import.
