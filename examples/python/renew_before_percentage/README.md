# renew_before_percentage

**Author: Sandeep Belgavi**

Companion to the guide *cert-manager 1.22 Validates renewBeforePercentage the Way It Renews: The Five-Minute Floor* on aicassindra.com
(https://aicassindra.com/blogs/distributed/cert_manager_1_22_renew_before_percentage_validation.html).

`renewal_check.py` ports the renewBeforePercentage parts of cert-manager's v1.21.4 and v1.22.0 webhook validation and the v1.22.0 renewal scheduler (RenewBeforeFromPercentage, desiredRenewalTime and the unchanged-update allowance) with Go-style integer nanoseconds, and prints both verdicts and the scheduled renewal for six cases. The interactive lab uses a JavaScript port of the same functions.

Files: renewal_check.py, test_renewal_check.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13 on Windows 11. Standard library only. No cluster is needed.

## Run

```
python renewal_check.py
python renewal_check.py --json
python -m unittest -v
```

## Expected output

```
1h at 5%                       1.21 checks 57m0s     -> accepted 1.22 checks 3m0s      -> create rejected unchanged update accepted scheduler renews 3m0s before expiry
1h at 95%                      1.21 checks 3m0s      -> rejected 1.22 checks 57m0s     -> create accepted unchanged update accepted scheduler renews 57m0s before expiry
1h at 9%                       1.21 checks 54m36s    -> accepted 1.22 checks 5m24s     -> create accepted unchanged update accepted scheduler renews 5m24s before expiry
90d at 10%                     1.21 checks 1944h0m0s -> accepted 1.22 checks 216h0m0s  -> create accepted unchanged update accepted scheduler renews 216h0m0s before expiry
24h at 25%, issuer caps at 8h  1.21 checks 18h0m0s   -> accepted 1.22 checks 6h0m0s    -> create accepted unchanged update accepted scheduler renews 2h0m0s before expiry
2h at 4%                       1.21 checks 1h55m12s  -> accepted 1.22 checks 4m48s     -> create rejected unchanged update accepted scheduler renews 4m48s before expiry
```

## Tests

Eight tests, several taken from the upstream pull request 9129 tests: the percentage arithmetic (including 6 percent of 1h being 3m36s), the mirror-image old and new checks, the exact error text, the (0,100) range, the exact minimum, the unchanged-update allowance, the scheduler's use of the issued lifetime and its precedence rules, and the case table.

## Limitations

- Only the duration and percentage rules are ported; ARI, renewal windows, issuer behaviour and the rest of Certificate validation are not.
- Whether the API server also ratchets the new CRD minimum and maximum for existing objects depends on the Kubernetes version and is not modelled.
- Verify with a dry-run apply against a 1.22 webhook.
