# Monitoring Coverage, Detection and Review Delay Are Three Measurements: An Agent Monitoring Audit After the Apollo Roadmap

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Monitoring Coverage, Detection and Review Delay Are Three Measurements: An Agent Monitoring Audit After the Apollo Roadmap* (https://aicassindra.com/blogs/agents/agent_monitoring_coverage_detection_review_delay.html).

`model.py` is the model behind the interactive lab. A help-desk agent fleet at Belgavi's Book Store produces 60 runs; some have no monitoring record, an asynchronous monitor flags runs at or above a threshold after a delay, and flags wait for a limited number of reviewers. An incident counts as caught only when a person starts reviewing it within 90 minutes of the run. Coverage, flag recall, review delay and end-to-end catches are reported separately.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install. No credentials are needed; `.env.example` lists the only optional setting, if any.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: the baseline covers 86.7% of runs, flags 83.3% of monitored incidents and catches 62.5% end to end. Lowering the threshold to 40 raises flag recall to 100% but adds 19 false flags, the median wait from flag to review grows to 67 minutes and only 25% of incidents are caught in time.

## Limitations

Scores, delays and incidents are seeded synthetic draws. The monitor is honest and the agent does not adapt to it, so this tests the evidence path, not resistance to evasion. Reviewers always recognise a flagged incident. All data is synthetic. Views are my own and do not represent any employer, past or present.
