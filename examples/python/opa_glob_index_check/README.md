# opa_glob_index_check

**Author: Sandeep Belgavi**

Companion to the guide *OPA 1.23.3: A Backslash Made the Rule Index Skip a glob.match Deny Rule* on aicassindra.com
(https://aicassindra.com/blogs/security/opa_1_23_3_glob_match_rule_index_backslash.html).

`compare.py` runs each policy in `policies/` twice per input with `opa eval`, once normally and once with
`--disable-indexing`, and reports every input whose decisions differ. Inputs are the base values plus one copy
per delimiter position with a backslash in front. `recorded_1.23.2.json` and `recorded_1.23.3.json` are its
output against the released Windows binaries (SHA-256 checked against the release assets): three
disagreements on 1.23.2, none on 1.23.3. `index_model.py` is a simplified Python model of the split mismatch
that reproduces those outcomes; it is not OPA's code.

Files: compare.py, index_model.py, test_glob_index.py, policies/glob.rego, policies/glob_multi.rego, policies/glob_safe.rego, recorded_1.23.2.json, recorded_1.23.3.json, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13.5 on Windows 11. Standard library only. An `opa` binary from the OPA releases page for the live comparison.

## Run

```
python index_model.py
python compare.py --opa path/to/opa --out my_results.json
python -m unittest -v
OPA_BIN=path/to/opa python -m unittest -v   (bash; in PowerShell set $env:OPA_BIN first)
```

## Expected output

`compare.py` exits 1 and prints `disagreements: 3` on 1.23.2 (`setup\.exe`, `bin.tool\.sh`, `etc:x\:conf`),
and exits 0 with `disagreements: 0` on 1.23.3. `index_model.py` prints the decision table in
`expected_output.txt`.

## Tests

Ten tests, all passing on Python 3.13.5 (one is skipped unless OPA_BIN is set; it also passed against both binaries): the bypass and its fix in the model, harmless backslashes, literal segments, a custom delimiter, the empty delimiter list meaning the default dot, the variant generator, both recorded result files, agreement between the model and the recorded binaries, and the live run.

## Limitations

- The model compresses the index to a segment count check; it reproduces the measured outcomes, not OPA internals.
- Only `glob.match` with literal patterns over `input` is exercised. Use the harness on your own policies and inputs.
- `--disable-indexing` is a diagnostic. Do not run production with it to work around the bug; upgrade to 1.23.3.
