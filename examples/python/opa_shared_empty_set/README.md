# opa_shared_empty_set

**Author: Sandeep Belgavi**

Companion to the guide *OPA 1.23.2: One Policy Could Mutate the Shared Empty Set and Change Unrelated Decisions* on aicassindra.com
(https://aicassindra.com/blogs/security/opa_1_23_2_interned_empty_set_mutation.html).

OPA advisory GHSA-3286-9922-cjp3 (fixed in 1.23.2, 9 December 2026): a set-valued single-value rule and a `contains` rule at the same reference could mutate the process-wide interned empty set. `run_probe.sh` starts one OPA server per version with two packages, `orders` (the trigger shape) and `refunds` (an unrelated authorization rule), and queries them in order. `find_shape.py` flags the trigger shape in a policy tree for review.

Files: `policies/orders.rego`, `policies/refunds.rego`, `data.json`, `run_probe.sh`, `probe_output.txt` (recorded on Windows amd64), `find_shape.py`, `test_find_shape.py`, `policies_rewritten/orders.rego` (the same grants without a `contains` rule at the shared reference) and `probe_output_rewritten.txt`.

## Prerequisites

Python 3.11 or newer; tested with Python 3.13 on Windows. Standard library only for the tests. No model provider is called and no credentials are needed.

## Run

```
python find_shape.py policies   # exit 1 when a candidate is found
python -m unittest -v
sh run_probe.sh                   # set OPA_OS and OPA_ARCH for non-Windows hosts
POLICY_DIR=policies_rewritten sh run_probe.sh   # the rewrite: refunds.allow stays false on both
python find_shape.py policies_rewritten          # exit 0, no candidates
```

## Expected results

| Step | OPA 1.23.1 | OPA 1.23.2 |
| --- | --- | --- |
| refunds.allow for a viewer, before | false | false |
| orders.roles with breakglass=true | alice and geetha both get admin | only alice gets admin |
| refunds.allow for a viewer, after | true | false |

With `POLICY_DIR=policies_rewritten`, both versions grant admin only to alice and `refunds.allow` stays false at every step (`probe_output_rewritten.txt`).

## Tests

The tests check reference normalisation, that the sample `orders` policy is flagged and `refunds` is not, that a lone `contains` rule is not flagged, and that the recorded output shows the flip only on 1.23.1.

## Limitations

- `find_shape.py` is a line-based heuristic; it can miss multi-line rule heads and flag safe code. Treat hits as review items.
- The probe uses the HTTP server; the advisory also lists the Go library, SDK and `opa eval` as affected, and the Wasm target and IR runtimes as not affected.
- Upgrade to 1.23.2 is the fix; the scanner only helps you find policies to retest.
