# Valkey 9.2.1 Starts Again With an Expired Root in Its CA Bundle: What 9.2.0 Changed and How to Audit

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/databases/valkey_9_2_1_tls_ca_bundle_validity.html.

`example.py` lists every certificate in a PEM CA bundle with its validity window and reports which ones were outside it, whether Valkey 9.2.0's load-time checks would have aborted TLS configuration, and whether the server certificate is expired or close to expiry, which 9.2.1 no longer stops at load time. `--make-fixtures DIR` writes a synthetic bundle with an expired retired root and a current root, signed with throwaway keys.

## Prerequisites

CPython 3.11 or newer and `pip install -r requirements.txt` (cryptography 46.0.7).

## Commands

From this directory:

```text
pip install -r requirements.txt
python example.py --make-fixtures fixtures
python example.py --ca fixtures/ca-bundle.pem --cert fixtures/server.pem
python -m unittest -v test_example.py
```

## Expected output

The audit exits 1 and prints one finding per expired CA and one for a server certificate that expires within `--warn-days` (default 21). The tests generate fresh certificates and assert the findings.

## Limitations

It does not run Valkey or OpenSSL chain building; it reads validity dates only. It does not check `tls-ca-cert-dir` hash links. All data is synthetic. Views are my own and do not represent any employer, past or present.
