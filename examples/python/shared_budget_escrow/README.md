# Shared Agent Budget: Check-Then-Act, Central Counter or Escrow

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Many Agents, One Budget: Conditional Decrements, Escrow Allocations and Reclaim* (https://aicassindra.com/blogs/system_design/agent_shared_budget_escrow.html) and the lab *Shared agent budget: check-then-act, central counter or escrow* (https://aicassindra.com/labs/system_design/agent_shared_budget_escrow.html).

`example.py` is a line-for-line port of the lab model with integer arithmetic and the same Park-Miller generator, so both produce identical numbers. Eight agent workers grant goodwill credit from one 6,000-point daily budget under four strategies: check-then-act, a central conditional decrement, escrow allocations, and escrow with reclaim. It also contains the reservation tool an agent should call: a SQLite conditional decrement, idempotent on the case id, that returns granted, refused or already granted.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13). Standard library only (sqlite3); nothing to install.

## Commands

From this directory:

```text
python example.py                  # metrics for every scenario in fixtures.json
python example.py --rows escrow    # one JSON line per request for one scenario
python example.py --reserve-demo   # the reservation tool on four requests
python example.py --write          # refresh expected.json
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: check-then-act approves 298 requests for 6,131 points (overspend 131); the central counter 296 for exactly 6,000 with 400 shared-counter operations; escrow 305 for 5,984 with 110 shared operations but 79 rejections while budget remained with other workers and 16 points stranded; escrow with reclaim 296 for 6,000 with 213 shared operations and a peak of 18 in one second. Pre-allocating everything gives 106 such rejections and 92 stranded points; a 20 ms mean gap makes check-then-act grant 7,494 points. `--reserve-demo` prints `['granted', 'granted', 'already granted', 'refused: budget exhausted']`.

## Limitations

Requests are handled one at a time in arrival order; real workers interleave and retry. A reclaim is modelled as instantaneous; in a real system it is a coordinated transfer that can fail. The figures describe this synthetic workload, not a production service. All data is synthetic. Views are my own and do not represent any employer, past or present.

## Configuration

`.env.example` documents the settings; this example needs none.
