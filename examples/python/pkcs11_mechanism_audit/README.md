# A Raw RSA Signing Interface Is a Forgery Oracle: Which PKCS#11 Mechanisms to Allow and Why 1024-Bit Keys Must Go

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Raw RSA Signing Interface Is a Forgery Oracle: Which PKCS#11 Mechanisms to Allow and Why 1024-Bit Keys Must Go* (https://aicassindra.com/blogs/security/rsa_raw_signing_oracle_pkcs11_mechanisms.html).

`audit.py` classifies RSA signing keys from an inventory by how many bytes of the signed block their callers choose, following Figure 5 of the Google DeepMind working paper of 6 November 2026: raw oracle (CKM_RSA_X_509 or no CKA_ALLOWED_MECHANISMS), CKM_RSA_PKCS with 65 or more caller bytes at 1024 bits, caller-supplied 64-byte and 32-byte digests, and hash-inside mechanisms. Direct access to a key overrides what the usual application sends. It flags RSA signing keys under 2048 bits for retirement. `toy_raw_oracle_demo` shows the multiplicative property with a toy key.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: the threshold is 65 bytes at 1024 bits; six signing keys classify as raw oracle (two), format no obstacle, digest at threshold, digest affine and hash inside; the toy forged signature verifies.

## Limitations

Reads a synthetic inventory; it does not talk to an HSM. The paper's attack costs are about 1024-bit keys. All data is synthetic. Views are my own and do not represent any employer, past or present.
