# Time-Ordered IDs When the Clock Steps Back: Duplicates, Waits and Logical Clocks in Snowflake-Style Generators

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Time-Ordered IDs When the Clock Steps Back: Duplicates, Waits and Logical Clocks in Snowflake-Style Generators* (https://aicassindra.com/blogs/distributed/snowflake_id_clock_step_back.html).

`model.py` is a rule model of Snowflake-style ID generators (timestamp in milliseconds, sequence bits) on a wall clock that steps back, with four strategies: ignore, refuse, wait and logical clock. The interactive lab on aicassindra.com runs the same rules in the browser.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: a 300 ms step back with 4 requests per millisecond gives 1,200 duplicate IDs when ignored, 1,196 refused requests when refused, 1,196 requests waiting up to 299 ms when waiting, and IDs up to 299 ms ahead of the wall clock with a logical clock; at 6 requests per millisecond with 2 sequence bits, waiting ends 1,000 ms late and the logical clock runs 1,000 ms ahead.

## Limitations

Whole milliseconds, one request at a time per worker, issuing takes no time, only worker 0 has a clock step, nothing is persisted across restarts. All data is synthetic. Views are my own and do not represent any employer, past or present.
