# curl_cn_fallback_check

**Author: Sandeep Belgavi**

Companion to the guide *curl 8.24.0 Removes NTLM and the OpenSSL Common Name Fallback: What Breaks and How to Check* on aicassindra.com
(https://aicassindra.com/blogs/networking/curl_8_24_ntlm_removed_cn_fallback.html).

curl 8.24.0 removed the Common Name fallback for builds that use OpenSSL or a fork: a server certificate without subjectAltName no longer verifies. `cn_probe.sh` serves a CN-only and a SAN certificate from a local Python TLS server and runs two curl builds against each. `find_cn_only_certs.py` scans PEM files and reports certificates that would fail.

Files: `cn_probe.sh`, `probe_output.txt` (curl.se Windows builds 8.23.0_3 and 8.24.0_1, both LibreSSL), `find_cn_only_certs.py`, `test_find_cn_only_certs.py` (builds throwaway certificates at run time), `test_probe_output.py`, `pin_probe.sh` and `pin_probe_output.txt` (temporary workaround: `--insecure` plus `--pinnedpubkey` on 8.24.0).

## Prerequisites

Python 3.11 or newer; tested with Python 3.13 on Windows. See `requirements.txt` for pinned packages. No model provider is called and no credentials are needed.

## Run

```
pip install -r requirements.txt
python find_cn_only_certs.py /path/to/certs   # exit 1 when a CN-only certificate is found
python -m unittest -v
CURL_OLD=/path/to/curl-8.23 CURL_NEW=/path/to/curl-8.24 sh cn_probe.sh
CURL_NEW=/path/to/curl-8.24 sh pin_probe.sh   # run after cn_probe.sh, which creates pki/
```

## Expected results

| Certificate | curl 8.23.0 | curl 8.24.0 |
| --- | --- | --- |
| CN=localhost, no subjectAltName | ok | error 60, no alternative certificate subject name matches |
| CN=localhost, SAN DNS:localhost | ok | ok |

## Tests

Certificate tests cover CN-only, DNS SAN, IP SAN, CA certificates and a two-certificate bundle. The recorded-output tests check the four probe lines and that neither Windows build supports `--ntlm`.

## Limitations

- The probe used LibreSSL builds; Schannel, wolfSSL, GnuTLS and other backends have their own name-checking rules.
- Both curl.se Windows builds already lacked NTLM, so the NTLM removal could not be observed with them.
- The scanner reads certificates you give it; it does not connect to servers. To check live endpoints, fetch their chains first.
