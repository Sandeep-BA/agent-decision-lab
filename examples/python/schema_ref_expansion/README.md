# schema_ref_expansion

**Author: Sandeep Belgavi**

Companion to the guide *A Tool Schema With Nested $ref Can Expand Exponentially* on aicassindra.com
(https://aicassindra.com/blogs/adk/adk_python_2_17_json_schema_ref_expansion_bounds.html).

`expand.py` builds a doubling schema, counts the expansions, depth and nodes of the fully inlined result without building it, and inlines with a depth and expansion budget that fails closed. `adk_measure.py` times ADK's internal `_dereference_schema` one level per process with a time limit.

Files: expand.py, adk_measure.py, test_expand.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer. The core module needs the standard library only. The ADK comparison was recorded with google-adk 2.16.1 and 2.17.0, each in its own virtual environment, with Python 3.13 on Windows 11.

## Run

On Linux or macOS, use `.venv-new/bin/python` in place of `.venv-new/Scripts/python`.

```
python expand.py
python -m unittest -v
python -m venv .venv-new && .venv-new/Scripts/python -m pip install -r requirements.txt
.venv-new/Scripts/python adk_measure.py 16 30
.venv-new/Scripts/python -m unittest -v
python -m venv .venv-old && .venv-old/Scripts/python -m pip install google-adk==2.16.1
.venv-old/Scripts/python adk_measure.py 16 30
```

## Expected output

```
levels  expansions  depth  inlined nodes  json bytes (inlined)  json bytes (with $defs)
     4          31      5             96                  1355                      529
     8         511      9           1536                 21755                      937
    10        2047     11           6144                 87035                     1143
    12        8191     13          24576                348155                     1353
    16      131071     17         393216             not built                     1773
    20     2097151     21        6291456             not built                     2193
    30  2147483647     31     6442450944             not built                     3243
budget 32/2048, 12 levels: more than 2048 expansions
google-adk 2.16.1, Python 3.13.5
  levels  8:       6.1 ms      1536 nodes
  levels  9:      12.0 ms      3072 nodes
  levels 10:      23.6 ms      6144 nodes
  levels 11:      50.3 ms     12288 nodes
  levels 12:      96.9 ms     24576 nodes
  levels 13:     193.5 ms     49152 nodes
  levels 14:     433.1 ms     98304 nodes
  levels 15:     835.1 ms    196608 nodes
  levels 16:    1779.2 ms    393216 nodes
google-adk 2.17.0, Python 3.13.5
  levels  8:       2.5 ms      1536 nodes
  levels  9:       4.6 ms      3072 nodes
  levels 10:       8.5 ms      6144 nodes
  levels 11:       8.8 ms  ValueError: Schema $ref expansion limit of 2048 exceeded.
  levels 12:       9.2 ms  ValueError: Schema $ref expansion limit of 2048 exceeded.
  levels 13:       9.0 ms  ValueError: Schema $ref expansion limit of 2048 exceeded.
  levels 14:       8.8 ms  ValueError: Schema $ref expansion limit of 2048 exceeded.
  levels 15:       9.1 ms  ValueError: Schema $ref expansion limit of 2048 exceeded.
  levels 16:       9.3 ms  ValueError: Schema $ref expansion limit of 2048 exceeded.
```

## Tests

Seven tests: the closed form, `count` against the built result, the budget failing closed, a cycle becoming a placeholder, sibling keywords surviving, ADK agreeing on node counts below its limit, and the 2.17.0 bounds (the ADK tests are skipped without google-adk).

## Limitations

- `_dereference_schema` is internal to ADK and may change; pin the version you measure.
- Times come from one Windows laptop; the doubling is what repeats.
- One schema family; real schemas mix shapes.
