# Put an Agent Platform Into Cells: Shuffle Sharding Keeps One Runaway Tenant From Taking Down Every Customer

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Put an Agent Platform Into Cells: Shuffle Sharding Keeps One Runaway Tenant From Taking Down Every Customer* (https://aicassindra.com/blogs/system_design/agent_platform_cells_shuffle_sharding.html).

`cells.py` places 1,000 synthetic agent tenants on 16 workers four ways: one shared pool, four cells of four workers, shuffle shards of two workers out of 16, and two cells of eight workers with shuffle shards of two inside each cell. A poison tenant takes down exactly the workers in its own shard. `example.py` counts the other tenants that end up down (every worker in their shard gone), degraded (some gone) or untouched, for one and for two poison tenants, and prints the exact hypergeometric probabilities next to the simulated counts. Placement uses FNV-1a and a 32-bit PRNG, not Python's salted `hash()`, so a tenant lands on the same workers in every process. `model.py` is the reference model for the browser lab *Cells and shuffle sharding: how far one bad tenant reaches* on aicassindra.com; it picks poison tenants from a seed and adds an option where a client does not retry on the other workers of its shard.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install. No credentials are needed.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`. With one poison tenant: shared pool 999 of 999 other tenants down; four cells 249 down, 750 untouched; shuffle shards of 2 out of 16 workers 4 down, 244 degraded, 751 untouched (exact: 1/120 down, 28/120 degraded); two cells with shuffle shards 16 down, 214 degraded. With two poison tenants the shuffle-sharded pool has 49 tenants down, more than twice the one-tenant figure, because four dead workers cover six possible shards. `model.py` presets: with retries inside the shard 0.8 percent of requests fail for shuffle shards of 2; without retries 13.11 percent do.

## Limitations

A worker is either up or down; real overload is gradual. Degraded tenants only stay up if the client retries on the other workers in its shard and the poison does not follow the retry. One deterministic placement of synthetic tenant ids; another id set gives slightly different counts around the exact expectation. All data is synthetic. Views are my own and do not represent any employer, past or present.
