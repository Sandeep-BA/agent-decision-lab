# sparse_query_cut

**Author: Sandeep Belgavi**

Companion to the guide *Cut a Sparse Query to Its Largest Weights and Measure the Lost Recall* on aicassindra.com
(https://aicassindra.com/blogs/ai/sparse_query_truncation_recall_max_sparse_dims.html).

`cut.py` keeps the largest weights of a sparse query and compares the top ten with the exact answer on a synthetic corpus of integers, for steep, medium and flat weight curves. `qdrant_check.py` sends the same queries to Qdrant 1.21 with `max_sparse_dims` and compares the scores.

Files: cut.py, qdrant_check.py, test_cut.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13 on Windows 11. `qdrant_check.py` needs a disposable Qdrant 1.21.0 or newer; it creates and deletes the collection `sparse_cut`.

## Run

```
python cut.py
python -m unittest -v
export QDRANT_URL=http://127.0.0.1:6333
python qdrant_check.py
```

## Expected output

```
steep weights, half every 4 ranks
  query terms  10 keep   4: recall@10 0.772, worst 0.6, unchanged top 10 0/40, same first 27, proven 0, postings 3207/8113 = 0.40
  query terms  10 keep   8: recall@10 0.945, worst 0.8, unchanged top 10 19/40, same first 35, proven 0, postings 6456/8113 = 0.80
  query terms  30 keep   4: recall@10 0.745, worst 0.4, unchanged top 10 2/40, same first 30, proven 0, postings 3089/24046 = 0.13
  query terms  30 keep   8: recall@10 0.868, worst 0.6, unchanged top 10 8/40, same first 36, proven 0, postings 6304/24046 = 0.26
  query terms  30 keep  12: recall@10 0.925, worst 0.7, unchanged top 10 17/40, same first 36, proven 0, postings 9457/24046 = 0.39
  query terms  30 keep  16: recall@10 0.970, worst 0.9, unchanged top 10 28/40, same first 38, proven 0, postings 12710/24046 = 0.53
  query terms  30 keep  24: recall@10 0.998, worst 0.9, unchanged top 10 39/40, same first 39, proven 6, postings 19117/24046 = 0.80
medium, half every 8
  query terms  10 keep   4: recall@10 0.630, worst 0.3, unchanged top 10 0/40, same first 18, proven 0, postings 3207/8113 = 0.40
  query terms  10 keep   8: recall@10 0.845, worst 0.6, unchanged top 10 5/40, same first 31, proven 0, postings 6456/8113 = 0.80
  query terms  30 keep   4: recall@10 0.487, worst 0.1, unchanged top 10 0/40, same first 15, proven 0, postings 3089/24046 = 0.13
  query terms  30 keep   8: recall@10 0.652, worst 0.2, unchanged top 10 0/40, same first 21, proven 0, postings 6304/24046 = 0.26
  query terms  30 keep  12: recall@10 0.772, worst 0.4, unchanged top 10 4/40, same first 26, proven 0, postings 9457/24046 = 0.39
  query terms  30 keep  16: recall@10 0.870, worst 0.5, unchanged top 10 6/40, same first 32, proven 0, postings 12710/24046 = 0.53
  query terms  30 keep  24: recall@10 0.943, worst 0.8, unchanged top 10 19/40, same first 38, proven 0, postings 19117/24046 = 0.80
flat, all equal
  query terms  10 keep   4: recall@10 0.385, worst 0.1, unchanged top 10 0/40, same first 12, proven 0, postings 3273/8113 = 0.40
  query terms  10 keep   8: recall@10 0.828, worst 0.4, unchanged top 10 8/40, same first 26, proven 0, postings 6538/8113 = 0.81
  query terms  30 keep   4: recall@10 0.098, worst 0.0, unchanged top 10 0/40, same first 1, proven 0, postings 3152/24046 = 0.13
  query terms  30 keep   8: recall@10 0.282, worst 0.0, unchanged top 10 0/40, same first 4, proven 0, postings 6442/24046 = 0.27
  query terms  30 keep  12: recall@10 0.500, worst 0.0, unchanged top 10 1/40, same first 10, proven 0, postings 9587/24046 = 0.40
  query terms  30 keep  16: recall@10 0.595, worst 0.0, unchanged top 10 0/40, same first 16, proven 0, postings 12737/24046 = 0.53
  query terms  30 keep  24: recall@10 0.875, worst 0.5, unchanged top 10 17/40, same first 29, proven 0, postings 19196/24046 = 0.80

Qdrant 1.21.0
max_sparse_dims 4: same ten scores as the Python scorer in 80 of 80 queries
max_sparse_dims 8: same ten scores as the Python scorer in 80 of 80 queries
max_sparse_dims 16: same ten scores as the Python scorer in 80 of 80 queries
max_sparse_dims None: same ten scores as the Python scorer in 80 of 80 queries
{'max_sparse_dims': 4, 'exact': True} -> 422 Validation error in JSON body: [internal.params.__all__: `max_sparse_dims` cannot be used together with `exact`]
{'max_sparse_dims': 0} -> 422 Validation error in JSON body: [internal.params.max_sparse_dims: value 0 invalid, must be 1 or larger]
```

## Tests

Six tests: the random stream against the JavaScript version, the measured recall, exact search against brute force, keeping every term, absolute weights, and the bound on the dropped score.

## Limitations

- Synthetic vectors with chosen weight curves; measure recall on your own queries.
- Posting reads are counted, not latency.
- No filters in the Qdrant check, and the default collection settings.
