# node_tls_resume_probe

**Author: Sandeep Belgavi**

Companion to the guide *Node.js Security Releases of 9 December 2026: TLS Trust, Renegotiation and Session Resumption Fixes* on aicassindra.com
(https://aicassindra.com/blogs/security/nodejs_december_2026_tls_trust_resumption.html).

One of the Node.js 9 December 2026 TLS fixes (CVE-2026-144277): a session obtained from a connection whose hostname check failed, with `rejectUnauthorized: false`, could be resumed later by a connection with `rejectUnauthorized: true` and be reported as authorized. `resume_probe.cjs` runs a local server whose certificate names other.test, connects as books.test without verification, then reuses the session with verification on.

Files: `make_pki.sh` (throwaway CA and server certificate, generated at run time), `resume_probe.cjs`, `probe_output.txt`, `test_probe_output.py`.

## Prerequisites

Python 3.11 or newer; tested with Python 3.13 on Windows. Standard library only for the tests. No model provider is called and no credentials are needed.

## Run

```
sh make_pki.sh
node resume_probe.cjs TLSv1.2
node resume_probe.cjs TLSv1.3
python -m unittest -v
```

## Expected results

On v24.23.0 the second connection resumes and reports `authorized: true` for both TLS 1.2 and 1.3. On v24.24.0 it fails with `ERR_TLS_CERT_ALTNAME_INVALID`. A fresh verified connection fails on both.

## Tests

The tests read the recorded output and check the four runs, the authorized resumption on the old release, the refusal on the patched release, and that unverified and fresh connections are never authorized.

## Limitations

- Only one of the sixteen CVEs in the release is probed; the article covers the others from the release notes.
- Local loopback only; no third-party host is contacted.
- Re-run the probe with the Node.js binary you deploy; the recorded output is from Windows builds.
