# cached_read_max_age

**Author: Sandeep Belgavi**

Companion to the guide *Cached Reads Behind Agent Decisions Need a Maximum Age* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_decisions_cached_reads_max_age.html).

`simulate.py` replays one synthetic working day at Belgavi's Book Store: book stock changes at the counter, and an agent answers 400 reservation requests through a read-through cache with a time to live. It compares four policies: use the cache, re-read when the cached value is older than a maximum age, decide from the cache but reserve with a conditional write at the source, and always read the source. `vectors.json` holds 60 random days that the interactive lab on aicassindra.com must reproduce exactly.

Files: simulate.py, test_simulate.py, vectors.json, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13 on Windows 11.

## Run

```
python simulate.py
python simulate.py '{"ttl": 60}'
python -m unittest -v
```

## Expected output

```
cache           {'stale': 66, 'wrong_promise': 20, 'missed': 6, 'late_refusal': 0, 'source_reads': 271, 'promised': 170, 'changes': 615, 'requests': 400}
max_age         {'stale': 29, 'wrong_promise': 5, 'missed': 0, 'late_refusal': 0, 'source_reads': 342, 'promised': 173, 'changes': 615, 'requests': 400}
check_at_write  {'stale': 66, 'wrong_promise': 0, 'missed': 6, 'late_refusal': 20, 'source_reads': 271, 'promised': 170, 'changes': 615, 'requests': 400}
source          {'stale': 0, 'wrong_promise': 0, 'missed': 0, 'late_refusal': 0, 'source_reads': 400, 'promised': 173, 'changes': 615, 'requests': 400}
cache, ttl  0: wrong promises 0, missed 0, source reads 400
cache, ttl  5: wrong promises 5, missed 0, source reads 342
cache, ttl 15: wrong promises 20, missed 6, source reads 271
cache, ttl 60: wrong promises 87, missed 38, source reads 119
```

## Tests

Seven tests: the policy table at the defaults, the TTL sweep, no wrong promise when reading the source (59 seeds), the conditional write turning every wrong promise into a refusal (59 seeds), the maximum age reading at least as often as the cache, the shared vectors, and input validation.

## Limitations

- One synthetic day in whole minutes with zero to three copies per book; the change rate is an input, not an observation.
- The conditional write is assumed atomic at the source; network failures, retries and cache stampedes are not modelled.
- No model is called: the agent decision is the rule reserve when the value it read is above zero.
