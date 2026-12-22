# qdrant_empty_filter

**Author: Sandeep Belgavi**

Companion to the guide *Qdrant 1.21 Rejects an Empty Filter That Deleted Every Point* on aicassindra.com
(https://aicassindra.com/blogs/databases/qdrant_1_21_empty_filter_deletes_all_points.html).

`filter_guard.py` sends eight filters to the delete, batch and query endpoints of every server in `QDRANT_URLS` and prints how many of ten points are left. `matches_all` finds filters that are true for every point before a request is sent, and `guarded_delete` also counts first and refuses a delete that is larger than expected.

Files: filter_guard.py, test_filter_guard.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13 on Windows 11. Live runs need disposable Qdrant servers; recorded with 1.20.4 and 1.21.0. The script creates and deletes the collection `filter_demo`.

## Run

```
export QDRANT_URLS=http://127.0.0.1:6333,http://127.0.0.1:6433
python filter_guard.py
python -m unittest -v
```

## Expected output

```
Qdrant 1.20.4 - 10 points before every delete
  filter                               query  delete  left  batch  left  guard says
  min_should, no conditions, count 0   422    200      0    200     0    matches all
  min_should, one condition, count 0   422    200      0    200     0    matches all
  same, nested in must                 422    200      0    200     0    matches all
  empty filter object                  200    200      0    200     0    matches all
  must with an empty list              200    200      0    200     0    matches all
  must_not any of an empty list        200    200      0    200     0    matches all
  must any of an empty list            200    200     10    200    10    selective
  one real condition                   200    200      8    200     8    selective
Qdrant 1.21.0 - 10 points before every delete
  filter                               query  delete  left  batch  left  guard says
  min_should, no conditions, count 0   422    422     10    422    10    matches all
  min_should, one condition, count 0   422    422     10    422    10    matches all
  same, nested in must                 422    422     10    422    10    matches all
  empty filter object                  200    200      0    200     0    matches all
  must with an empty list              200    200      0    200     0    matches all
  must_not any of an empty list        200    200      0    200     0    matches all
  must any of an empty list            200    200     10    200    10    selective
  one real condition                   200    200      8    200     8    selective
```

## Tests

Four tests: the table, 441 generated filters checked against a direct reading of the filter rules, the live servers, and the guarded delete. The live tests are skipped without `QDRANT_URLS`.

## Limitations

- REST only; gRPC was not tested.
- The guard knows filters that are always true by their shape, not conditions that happen to match all your data; the count covers those.
- Points can change between the count and the delete.
