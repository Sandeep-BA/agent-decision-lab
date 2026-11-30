# A Leaked App Secret Stays Valid After You Delete the Commit: Responding When Attackers Use Agents

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Leaked App Secret Stays Valid After You Delete the Commit: Responding When Attackers Use Agents* (https://aicassindra.com/blogs/security/leaked_app_secret_response_agent_speed.html).

`signals.py` implements three hunting rules from Microsoft Threat Intelligence's 5 November 2026 report over service principal sign-in records: a secret failure (AADSTS7000215 or AADSTS7000222) followed by a success for the same application, one address reaching three or more applications with mixed success, and one application getting tokens for Resource Manager, Key Vault, Storage and Graph within ten minutes. `exposure_end` adds the documented maximum default access-token lifetime to the last token issued. `example.py` runs the rules over a synthetic morning of sign-ins.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: four findings, the failure-then-success for the abused application and for a second application whose success came from its normal job (a lead, not a compromise), the outside address touching three applications, and the four-resource fan-out; a stale secret that never succeeds is not a finding; access removed at 70 minutes after a token issued at 64 minutes ends at 154 minutes.

## Limitations

Heuristics on synthetic records using documentation addresses (RFC 5737); tune before alerting on real logs. All data is synthetic. Views are my own and do not represent any employer, past or present.
