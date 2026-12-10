# nginx_advisory_exposure

**Author: Sandeep Belgavi**

Companion to the guide *nginx 1.31.11 and 1.30.9: Six Advisories and the Configurations They Depend On* on aicassindra.com
(https://aicassindra.com/blogs/networking/nginx_december_2026_advisories_config_exposure.html).

nginx 1.31.11 and 1.30.9 (9 December 2026) fix six vulnerabilities whose triggers depend on configuration. `scan_nginx.py` reads a configuration (preferably `nginx -T` output) and reports, for each CVE, whether the configuration meets the condition named in the CHANGES file, with the evidence it found.

Files: `scan_nginx.py`, `test_scan_nginx.py`, `samples/store_front.conf`, `samples/static_only.conf` (synthetic), `expected_output.json` (store_front).

## Prerequisites

Python 3.11 or newer; tested with Python 3.13 on Windows. Standard library only for the tests. No model provider is called and no credentials are needed.

## Run

```
nginx -T > full.conf && python scan_nginx.py full.conf
python scan_nginx.py samples/store_front.conf
python -m unittest -v
```

## Expected results

`store_front.conf` meets five conditions (subrequest while discarding a body, TLS 1.3 keepalive, underscores_in_headers with FastCGI, variable root with $document_root, HTTP/3 with OCSP stapling); `static_only.conf` meets only the mp4 condition.

## Tests

The tests check both samples, that underscores_in_headers without a FastCGI/SCGI/uwsgi backend is not flagged, that comments are ignored, and the fixed-version check for both branches.

## Limitations

- Meeting a condition does not prove exploitability, and not meeting one is not a reason to delay the upgrade.
- Parsing is statement-based: quoted '#' characters, map blocks and included files without `nginx -T` are not handled.
- The TLS 1.3 keepalive condition applies to almost every TLS server; it is listed for completeness.
