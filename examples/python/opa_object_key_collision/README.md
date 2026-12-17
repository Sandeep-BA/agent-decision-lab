# opa_object_key_collision

**Author: Sandeep Belgavi**

Companion to the guide *OPA 1.23.3: Object Comprehension Keys That Shared a Hash Bucket Could Vanish From Lookups* on aicassindra.com
(https://aicassindra.com/blogs/security/opa_1_23_3_object_comprehension_hash_collision.html).

`bucket_model.py` is a teaching model of a bucketed map whose composite keys hash by the sum of their
elements, with a buggy and a fixed overwrite side by side. It inserts every order of a key and its reversed
decoy up to length three (14 sequences) and checks that every inserted key can still be looked up.
`table.py` evaluates `policies/coll.rego` and the safe rewrite `policies/coll_safe.rego` on the inputs in
`inputs/` with a real `opa` binary and prints deny, count and lookup results; `recorded_1.23.2.json` and
`recorded_1.23.3.json` are its output against the released Windows binaries.

Files: bucket_model.py, table.py, test_collision.py, policies/coll.rego, policies/coll_safe.rego, inputs/*.json, recorded_1.23.2.json, recorded_1.23.3.json, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13.5 on Windows 11. Standard library only. An `opa` binary for `table.py`.

## Run

```
python bucket_model.py
python table.py --opa path/to/opa
python -m unittest -v
OPA_BIN=path/to/opa python -m unittest -v   (bash; in PowerShell set $env:OPA_BIN first)
```

## Expected output

```
14 sequences checked
key, decoy, key      buggy lost ['decoy'] (size still 2), fixed lost []
decoy, key, decoy    buggy lost ['key'] (size still 2), fixed lost []
fixed model lost keys in 0 sequences
```

On 1.23.2, `table.py` shows `decoy, key, decoy` with an empty deny, count 2 and one key found by lookup; the
safe rewrite denies every order on both versions.

## Tests

Eight tests, all passing on Python 3.13.5 (one is skipped unless OPA_BIN is set; it also passed against both binaries): permutations collide, fourteen sequences, only the buggy model loses keys and only in the two orders 1.23.2 lost them, the size counter hides the loss, the recorded 1.23.2 bypass, model and binary agree, the fixed binary, and the live run.

## Limitations

- The model reproduces the measured behaviour, not OPA source code.
- Only array keys of two strings are exercised. Sets and objects as keys hash the same way and deserve the same test.
- The safe rewrite uses string keys joined with a separator that must not appear in the values.
