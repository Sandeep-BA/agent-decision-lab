# http_heuristic_freshness

**Author: Sandeep Belgavi**

Companion to the guide *Heuristic Freshness: Why Chrome Reuses Files Without Cache-Control* on aicassindra.com
(https://aicassindra.com/blogs/networking/http_heuristic_freshness_no_cache_control.html).

`freshness.py` models when a private cache reuses a response, checks it with a conditional request, or loads it again, while the file changes after 30 seconds. `chrome_probe.cjs` records what an installed Chrome does with thirteen kinds of responses from a local server.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: freshness.py, chrome_probe.cjs, measured_chrome.json, vectors.json, test_freshness.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer for the model. The probe needs Node.js 20 or newer, `npm install playwright-core@1.65.2` and an installed Chrome (recorded with 159.0.8154.113).

## Run

```
python freshness.py
python -m unittest -v
python freshness.py --vectors > vectors.json
node chrome_probe.cjs my_chrome.json
```

## Expected output

`expected_output.txt`: a file changed one day ago with `Last-Modified` only is loaded once and reused seven times, six of them after the change. `measured_chrome.json` holds the recorded browser run.

## Tests

Eight tests: lifetimes per header, the effect of private, no-cache and no-store, request counts, agreement with the recorded Chrome run, invalid settings, and `vectors.json` is current.

## Limitations

- One address, one GET response with status 200 and a private cache. Age, Vary, Expires and shared caches are not modelled.
- Ten percent is an observation in one Chrome version and a typical value named by RFC 9111, not a rule.
- The probe takes about 30 seconds and uses no request interception, because interception disables the HTTP cache.
