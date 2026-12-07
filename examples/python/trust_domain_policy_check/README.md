# Istio 1.32.1 Makes ztunnel Enforce Trust Domains: Review ALLOW and DENY Policies Before Upgrading

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/distributed/istio_1_32_1_ztunnel_trust_domain_policies.html

A scanner for Istio AuthorizationPolicy manifests that finds rules using `trustDomains`, `notTrustDomains` or the `source.trustDomain` condition and predicts their behaviour in ztunnel before and after Istio 1.32.1, following advisory GHSA-2crx-44xc-8wq7.

## Prerequisites

Python 3.11 or later. Standard library only; `requirements.txt` is empty on purpose.

## Commands

```text
python demo.py
python demo.py path/to/policies.yaml ...
python -m unittest discover -v
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

All data is synthetic (Belgavi's Book Store help-desk cases and services). Nine findings on the synthetic policies: the trust-domain-only DENY that denied nothing, the ALLOW that admitted other trust domains, the DENY that denied more, condition variants, two rules that 1.32.1 cannot express (omitted or broadened) and one waypoint policy that is not affected. `recorded-output.json` is the output of `python demo.py` on December 7, 2026.

## Limitations

Reads manifests only and assumes selector or namespace-wide policies apply to ambient workloads without a waypoint; it cannot see your topology. Predictions come from the advisory text, not from running ztunnel. Test with real identities after upgrading.

Views are my own and do not represent any employer, past or present.
