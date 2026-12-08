# indexed_job_budget

**Author: Sandeep Belgavi**

Companion to the guide *Kubernetes Indexed Jobs: Give Each Index Its Own Retry Budget* on aicassindra.com
(https://aicassindra.com/blogs/distributed/kubernetes_job_backoff_limit_per_index.html).

A small offline model of the documented Job rules for `backoffLimit`, `backoffLimitPerIndex` and
`maxFailedIndexes`. It replays a fixed script of pod outcomes per index (synthetic: a nightly cover-thumbnail
rebuild for Belgavi's Book Store, 100 shards) and reports what the Job controller would conclude.

- `demo.py`: the model and a runner over `fixtures.json`.
- `fixtures.json`: three nights (scattered transient failures, one corrupt shard, a broken image) and six specs.
- `expected_output.json`: output of `python demo.py`.
- `test_demo.py`: pins the expected output plus the shape of the Kubernetes documentation's own example
  (`failedIndexes: 0,2,4,6,8`, ten failed pods).

## Prerequisites

Python 3.11 or newer, standard library only. Tested with Python 3.13. No cluster is used.

## Run

```
python demo.py
python -m unittest -v
```

Summary of the expected output:

| Case | Status | Completed | Failed indexes | Pods |
| --- | --- | --- | --- | --- |
| transient_global_default | Failed, BackoffLimitExceeded | 53 | | 60 |
| transient_per_index_1 | Complete | 100 | | 110 |
| bad_shard_global_default | Failed, BackoffLimitExceeded | 99 | | 106 |
| bad_shard_per_index_2 | Failed, FailedIndexes | 99 | 42 | 107 |
| broken_image_per_index_2 | Failed, FailedIndexes | 0 | 0-99 | 300 |
| broken_image_per_index_2_max_failed_5 | Failed, MaxFailedIndexesExceeded | 0 | 0-9 | 210 |

`MaxFailedIndexesExceeded` is this model's label; the real Job reports its own reason string in the Failed condition.

## Model rules

- `backoffLimit` defaults to 6, or to 2147483647 when `backoffLimitPerIndex` is set.
- Global mode: the Job fails once failed pods exceed `backoffLimit`; remaining indexes never run.
- Per-index mode: an index fails once its failed pods exceed `backoffLimitPerIndex`; others continue;
  the Job is Failed if any index failed.
- `maxFailedIndexes`: when failed indexes exceed it, the model stops starting pods.

## Limitations

- Time advances in rounds; there is no exponential back-off delay (10 s, 20 s, 40 s, capped at 10 minutes),
  no scheduling, no termination lag and no pod failure policy. Real pod counts differ.
- Retries queue behind indexes that have not started yet, which is why the capped broken-image case reaches 210 pods: all 100 indexes fail twice before the third round. A real controller's ordering depends on back-off timing.
- `restartPolicy: OnFailure` container restarts are not modelled; per-index back-off requires `Never`.
- Not tested against a real cluster in this repository.
