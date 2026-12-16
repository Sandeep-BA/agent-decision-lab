# review_queue_wip

**Author: Sandeep Belgavi**

Companion to the guide *Agent Proposals Need a WIP Limit: Backpressure on the Human Review Queue* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_proposals_review_queue_wip_limit.html) and to the lab
*Agent review queue: WIP limit, staleness and reviewer load*
(https://aicassindra.com/labs/system_design/agent_review_queue_wip_limit.html).

`review_queue_model.py` is a deterministic minute-by-minute model of an agent drafting refund and return proposals
for Belgavi's Book Store and a pool of identical reviewers approving them. A work-in-progress (WIP) limit counts
proposals being planned, waiting and in review. When it is reached the agent either defers the case (keeps it as a
case) or drops it to manual handling. Proposals older than their validity are discarded at review time.

It is a line-for-line port of the lab's JavaScript model. The two were compared over 4,608 input combinations with
no differences.

Files: review_queue_model.py, test_review_queue_model.py, recorded_output.txt, expected_output.json,
requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only. Recorded with Python 3.13.5 on Windows 11. No credentials, network
or model provider are used; `.env.example` is empty on purpose.

## Run

```
python review_queue_model.py
python review_queue_model.py --json
python -m unittest -v
```

## Expected results

Defaults: 60 proposals an hour, 3 reviewers at 4 minutes each (45 an hour), 5 minutes of agent planning per case,
proposals valid for 60 minutes, 1 minute to discard a stale one, an 8 hour shift.

```
no_limit           stale_proposals   approved 336 expired  78 p50 wait  55 min  utilization  98.8%  held   0  dropped   0
wip_12             fresh_reviews     approved 357 expired   0 p50 wait   7 min  utilization  99.2%  held 114  dropped   0
wip_12_drop        cases_dropped     approved 357 expired   0 p50 wait   7 min  utilization  99.2%  held   0  dropped 114
wip_8              fresh_reviews     approved 357 expired   0 p50 wait   2 min  utilization  99.2%  held 118  dropped   0
wip_6              reviewers_starved approved 318 expired   0 p50 wait   0 min  utilization  88.3%  held 159  dropped   0
wip_3              reviewers_starved approved 159 expired   0 p50 wait   0 min  utilization  44.2%  held 318  dropped   0
agent_40_per_hour  fresh_reviews     approved 316 expired   0 p50 wait   0 min  utilization  87.8%  held   0  dropped   0
valid_4_hours      queue_growing     approved 357 expired   0 p50 wait  59 min  utilization  99.2%  held   0  dropped   0
free_discard       stale_proposals   approved 357 expired  58 p50 wait  59 min  utilization  99.2%  held   0  dropped   0
```

`expected_output.json` holds every field for each scenario.

## Tests

Nine tests, all passing on Python 3.13.5: the default, WIP 12 with defer and drop, limits that starve reviewers,
a long validity that hides growth, conservation (every created proposal is approved, expired or still waiting),
equality with `expected_output.json`, input validation and the nearest-rank percentile.

## Limitations

- Arrivals are evenly spaced and every review takes exactly the same time. Real queues are burstier, so real waits
  are longer at the same averages.
- Staleness is a fixed validity. In practice a proposal is stale when the order, shipment or customer record it was
  based on changes, which this model does not represent.
- Reviewers are identical and always available for the whole shift.
- Deferred cases are not given a deadline; a real system needs one, or a path to a person.
