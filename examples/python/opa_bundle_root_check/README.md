# OPA 1.23 Roots Bundles at Their .manifest File: Re-Sign and Check Layouts Before Upgrading

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/security/opa_1_23_bundle_manifest_root.html.

`example.py` checks a bundle's file list against the bundle-root rules of OPA v1.23.0 (released 2026-11-26): the directory holding `.manifest` is the root, files above it drop out, a tarball must carry `.manifest` at the archive root, signature names are root-relative with `/`, and only a file named exactly `.manifest` counts. It reports where `data.json` files land before and after. `probe_layouts.py` runs the released v1.22.4 and v1.23.0 binaries on the same synthetic layouts; `measured-opa-1.22.4-vs-1.23.0.md` records the results.

## Prerequisites

CPython 3.11 or newer. For `probe_layouts.py`, the OPA v1.22.4 and v1.23.0 binaries for your platform, checked against their published SHA256 files.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
python probe_layouts.py <folder with v1.22.4/opa.exe and v1.23.0/opa.exe>
```

## Expected output

`expected.json` holds the check results for `cases.json`; the measured table is in `measured-opa-1.22.4-vs-1.23.0.md`.

## Limitations

The checker models the rules in the release notes; it is not OPA. Bundles downloaded by the bundle plugin keep the old behaviour with a warning in v1.23.0. All data is synthetic. Views are my own and do not represent any employer, past or present.
