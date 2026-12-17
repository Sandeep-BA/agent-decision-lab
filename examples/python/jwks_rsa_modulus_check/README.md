# jwks_rsa_modulus_check

**Author: Sandeep Belgavi**

Companion to the guide *Kubernetes 1.38 Rejects OIDC Signing Keys Larger Than 4096 Bits: Check Your Issuer JWKS First* on aicassindra.com
(https://aicassindra.com/blogs/security/kubernetes_1_38_oidc_rsa_4096_jwks.html).

`jwks_check.py` fetches an issuer's discovery document, follows `jwks_uri` and reports the modulus
size of every RSA key, flagging keys over 4096 bits (the go-jose v4.1.9 `MaxRSAModulusBits` that Kubernetes
1.38.0 pins). Keys with an `x5c` chain also have each certificate's public key checked with the
`cryptography` package. `make_sample.py` writes `sample_jwks.json` with synthetic moduli of exact bit lengths;
they are numbers for size checks, not usable keys.

Files: jwks_check.py, make_sample.py, sample_jwks.json, test_jwks_check.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13.5 on Windows 11 and cryptography 51.0.1 (pinned; needed only for `x5c` chains and the tests).

## Run

```
python -m venv .venv
.venv\Scripts\activate   (Windows; on Linux or macOS: source .venv/bin/activate)
pip install -r requirements.txt
python make_sample.py
python jwks_check.py --file sample_jwks.json
python jwks_check.py --issuer https://your-issuer.example
python -m unittest -v
```

## Expected output

`jwks_check.py --file sample_jwks.json` exits 1 and ends with:

```
2 of 6 keys over the 4096-bit limit
```

## Tests

Six tests, all passing with cryptography 51.0.1: 4096 bits accepted and 4097 rejected, a 2048 plus 8192 rotation set reports one key over, a leading zero byte does not inflate the size, the sample file summary, and an `x5c` certificate over and within the limit. Certificates are generated at run time; no key material is stored.

## Limitations

- It checks sizes only. It does not validate signatures, `use` or `alg`, or whether the API server will accept the issuer.
- If the API server uses a `discoveryURL`, pass it with `--discovery-url`; that is where the server looks.
- The limit is go-jose v4.1.9 as pinned by Kubernetes 1.38.0. Other builds may pin a different version.
