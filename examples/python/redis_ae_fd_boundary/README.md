# Redis 8.12.1 Fixes TLS Clients That Hang at File Descriptor 1024

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/databases/redis_8_12_1_tls_fd_boundary_hang.html

A Python model of the Redis event loop file-event array as described in pull request 16307 and the 8.12.1 `ae.c`: lazy growth from 1,024 records, the old accessor bound (`setsize`) and the fixed bound (`nevents`), and a TLS-style accept that reads the mask before registering.

## Prerequisites

Python 3.11 or later. Standard library only; `requirements.txt` is intentionally empty of third-party packages.

## Commands

```text
python demo.py
python -m unittest discover -v
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

With sequential descriptors up to 4,300 and a set size of 10,128, the old bound reads out of bounds exactly at descriptors 1,024, 2,048 and 4,096 when the stray value has no readable bit, and the array grows to 8,192. If a stray read reports readable, that descriptor is never registered and every later descriptor is read out of bounds too. With the fixed bound there are no out-of-bounds reads.

## Limitations

This is a model of the published source, not Redis itself. It does not build or run Redis, does not model memory contents after the array, and does not measure anything about a real server.

Views are my own and do not represent any employer, past or present.
