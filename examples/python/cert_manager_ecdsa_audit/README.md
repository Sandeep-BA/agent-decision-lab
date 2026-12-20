# cert_manager_ecdsa_audit

**Author: Sandeep Belgavi**

Companion to the guide *cert-manager 1.22 Moves ECDSA to P-384: Find What Changes at Renewal* on aicassindra.com
(https://aicassindra.com/blogs/security/cert_manager_1_22_ecdsa_p384_default_key_usage.html).

`audit.py` reads Certificate objects as JSON and lists those that cert-manager 1.22 will issue differently, soonest renewal first, following the published upgrade guide. `curves.sh` compares P-256 and P-384 with the local OpenSSL.

Files: audit.py, test_audit.py, certificates.json, curves.sh, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13 on Windows 11. `curves.sh` needs Bash and OpenSSL 3; recorded with OpenSSL 3.2.2. `kubectl` is only needed to export your own Certificates.

## Run

```
python audit.py
python -m unittest -v
kubectl get certificates -A -o json > certs.json
python audit.py certs.json
bash curves.sh
```

## Expected output

```
5 of 8 Certificates change
2026-12-24T08:00:00Z  shop/catalog  issuer shop-ca
    P-256 becomes P-384 at the next issuance
    set the size annotation on the Ingress
2026-12-28T08:00:00Z  shop/help-desk  issuer shop-ca
    keeps its P-256 key; a ReusedLegacyKey event at each issuance
    stops requesting key encipherment
2027-01-05T08:00:00Z  shop/returns-api  issuer shop-ca
    stops requesting key encipherment
2027-01-20T08:00:00Z  shop/storefront  issuer shop-ca
    P-256 becomes P-384 at the next issuance
    stops requesting key encipherment
2027-02-03T08:00:00Z  shop/search  issuer partner-ca
    stops requesting key encipherment
denied by a policy with ECDSA maxSize 256: ['storefront', 'catalog']

OpenSSL 3.2.2 4 Jun 2024 (Library: OpenSSL 3.2.2 4 Jun 2024)
P-256  request 228 bytes  self-signed certificate 439 bytes  signature 71 bytes
P-384  request 292 bytes  self-signed certificate 500 bytes  signature 103 bytes
                              sign    verify    sign/s verify/s
 256 bits ecdsa (nistp256)   0.0000s   0.0003s  28984.7   3049.0
 384 bits ecdsa (nistp384)   0.0027s   0.0025s    368.0    397.9
```

## Tests

Eight tests on the sample: only an unset ECDSA size moves, a key that is never rotated stays, explicit usages do not change, Ed25519 and RSA, the order of the report, policy denials, and who owns a generated Certificate.

## Limitations

- No cluster and no cert-manager installation was used; the rules come from the upgrade guide.
- Issuer and CA limits are not visible in a Certificate and must be checked separately.
- Speeds from `openssl speed` depend on the CPU and on the OpenSSL build.
