# A Kubernetes CronJob Skipped Its Run: startingDeadlineSeconds, concurrencyPolicy and the 100 Missed Schedules Warning

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Kubernetes CronJob Skipped Its Run: startingDeadlineSeconds, concurrencyPolicy and the 100 Missed Schedules Warning* (https://aicassindra.com/blogs/distributed/kubernetes_cronjob_missed_schedules.html).

`model.py` is the rule model behind the interactive lab. It follows the CronJob controller at Kubernetes v1.37.2 (`mostRecentScheduleTime`, `nextScheduleTime` and `syncCronJob` in `pkg/controller/cronjob`) for a schedule of every N minutes: missed-time counting, the 100-missed warning, `startingDeadlineSeconds`, the three concurrency policies, controller downtime, suspension and a controller reaction lag. The site's JavaScript port is checked against it preset by preset.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: after 112 minutes of controller downtime only the most recent missed minute starts (a TooManyMissedTimes warning without a deadline, none with 200 s); 48 hourly runs missed over two days produce no warning and one start; Forbid with a 12-minute job on a 5-minute schedule starts 3 of 8, two of them late; Replace deletes 7 jobs and finishes none; a 5 s deadline with a 15 s reaction lag starts nothing and records no event.

## Limitations

A model read from source, not a cluster run; only interval schedules, whole seconds, and no API errors or informer delays beyond the fixed lag. All data is synthetic. Views are my own and do not represent any employer, past or present.
