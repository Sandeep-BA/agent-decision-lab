# cosign_threshold_flags

**Author: Sandeep Belgavi**

Companion to the guide *cosign 3.1.7 Adds Rekor and Timestamp Thresholds to verify* on aicassindra.com
(https://aicassindra.com/blogs/security/cosign_3_1_7_rekor_timestamp_thresholds.html).

`flag_migration.py` rewrites cosign verify arguments from the deprecated `--insecure-ignore-tlog`, `--use-signed-timestamps` and `--private-infrastructure` flags to the threshold flags added in cosign 3.1.7, and marks the rewrites that change behaviour. `run_verify.py` runs a cosign binary with each variant against a public image and records exit codes and key messages; `measured_cosign_3_1_7.json` and `measured_cosign_3_1_6.json` are the recorded runs with the release binaries.

All data is synthetic (Belgavi's Book Store). No secrets are needed: `.env.example` is empty on purpose.

Files: flag_migration.py, run_verify.py, measured_cosign_3_1_7.json, measured_cosign_3_1_6.json, test_flag_migration.py, expected_output.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13.5 on Windows 11. run_verify.py needs a cosign release binary (3.1.7 and, for comparison, 3.1.6), checked against the published checksums, and network access to the registry and the public Sigstore services.

## Run

```
python flag_migration.py
python flag_migration.py 'cosign verify IMAGE --use-signed-timestamps=true'
python -m unittest -v
python run_verify.py path/to/cosign > measured.json
```

## Expected output

```
before: cosign verify registry.belgavi.example/desk:1.4 --certificate-identity-regexp .* --certificate-oidc-issuer https://issuer.example --insecure-ignore-tlog=true --use-signed-timestamps
after:  cosign verify registry.belgavi.example/desk:1.4 --certificate-identity-regexp '.*' --certificate-oidc-issuer https://issuer.example --rekor-threshold=0 --timestamp-threshold=1
 - insecure-ignore-tlog=true became --rekor-threshold=0 (same meaning, still insecure)
 - CHECK use-signed-timestamps=true became --timestamp-threshold=1, which is stricter: it requires a signed timestamp, while the old flag only verified one if present. Run verify on real images before switching; drop the flag instead if no timestamp is expected.
 - requires cosign 3.1.7 or newer: 3.1.6 fails with unknown flag
```

## Tests

Eight tests: the tlog, timestamp and private-infrastructure rewrites, argument order, thresholds above one and environment variables, plus four assertions on the recorded runs (the old flag passes and the new one fails for a signature without a timestamp, deprecation messages, rekor-threshold=0 equal to ignoring the log, and 3.1.6 rejecting the new flags).

## Limitations

- The recorded image is a public release image whose signature has no signed timestamp; images in the Sigstore bundle format behave differently.
- The rewrite does not parse every cosign flag syntax, such as a flag value in the next argument.
