# credential_snapshot_signing

**Author: Sandeep Belgavi**

Companion to the guide *Sign Each Request With One Credential Snapshot: Torn Reads of Temporary AWS Credentials* on aicassindra.com
(https://aicassindra.com/blogs/aws/aws_credentials_torn_snapshot_signing.html).

A temporary credential has three parts: access key, secret key and session token. If each property read can refresh the credential, a signer that reads them one by one can mix parts from different renewals. `snapshot.py` reproduces the pattern with a stand-in signer and a verifier; `botocore_probe.py` shows the same with botocore's `RefreshableCredentials` and `SigV4Auth`, offline, before and after `get_frozen_credentials()`.

Files: `snapshot.py`, `test_snapshot.py`, `expected_output.json`, `botocore_probe.py`, `botocore_probe_output.txt`.

## Prerequisites

Python 3.11 or newer; tested with Python 3.13 on Windows. See `requirements.txt` for pinned packages. No model provider is called and no credentials are needed.

## Run

```
python snapshot.py
python -m unittest -v
# optional: pip install botocore==1.44.22 && python botocore_probe.py
```

## Expected results

With a 60-minute credential nothing renews during signing. With a 14- or 9-minute credential, botocore renewed 4 times while signing one request and the Authorization header named renewal 5 while the token came from renewal 3; with `get_frozen_credentials()` it renewed once and all parts matched.

## Tests

The tests check the consistent long-lived case, the torn short-lived case (key from renewal 2, token from renewal 4, rejected by the verifier) and the frozen snapshot.

## Limitations

- No AWS endpoint is called; the probe signs a local `AWSRequest` with synthetic values.
- The stand-in verifier is not SigV4; it only shows why a mixed set fails.
- Renewal counts depend on botocore's refresh windows (15 minutes advisory, 10 minutes mandatory in 1.44.22).
