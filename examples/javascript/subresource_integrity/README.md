# subresource_integrity

**Author: Sandeep Belgavi**

Companion to the guide *Subresource Integrity for CDN Scripts: What Chrome Blocks* on aicassindra.com
(https://aicassindra.com/blogs/security/subresource_integrity_cdn_scripts.html).

`sri_matrix.cjs` starts two local HTTP servers on different ports, a shop page and a CDN (two origins), and loads one third-party script in Chrome under nine combinations of `integrity`, `crossorigin` and the CORS header. `sri.cjs` computes the sha384 value for a file and applies the specification's rule (only the strongest algorithm counts) so a build step can check a pin before a page is published.

Files: sri_matrix.cjs, sri.cjs, sri.check.cjs, expected_output.json, .env.example.

## Prerequisites

Node.js 18 or newer, no packages; recorded with Node.js 22.17.0 on Windows 11. The Chrome matrix needs playwright-core and an installed Chrome (recorded with Chrome 159.0.8154.108).

## Run

```
node sri.cjs sri_matrix.cjs
node --test sri.check.cjs
export PLAYWRIGHT_CORE=/path/to/node_modules/playwright-core
node sri_matrix.cjs > out.json
node --test sri.check.cjs
```

## Expected output

```
{
 "chrome": "159.0.8154.108",
 "results": [
  {
   "case": "no integrity, no crossorigin",
   "ran": true,
   "console": ""
  },
  {
   "case": "matching sha384, crossorigin, CORS header",
   "ran": true,
   "console": ""
  },
  {
   "case": "matching sha384, crossorigin, no CORS header",
   "ran": false,
   "console": "Access to script at 'http://127.0.0.1:53534/lib.js?c=2' from origin 'http://127.0.0.1:5353"
  },
  {
   "case": "matching sha384, no crossorigin attribute",
   "ran": false,
   "console": "Subresource Integrity: The resource 'http://127.0.0.1:53534/lib.js?c=3' has an integrity a"
  },
  {
   "case": "file changed on the CDN",
   "ran": false,
   "console": "Failed to find a valid digest in the 'integrity' attribute for resource 'http://127.0.0.1:"
  },
  {
   "case": "two hashes, both match",
   "ran": true,
   "console": ""
  },
  {
   "case": "wrong sha256, matching sha384",
   "ran": true,
   "console": ""
  },
  {
   "case": "matching sha256, wrong sha384",
   "ran": false,
   "console": "Failed to find a valid digest in the 'integrity' attribute for resource 'http://127.0.0.1:"
  },
  {
   "case": "unknown algorithm only",
   "ran": true,
   "console": "Error parsing 'integrity' attribute ('md5-AAAA'). The specified hash algorithm must be one"
  }
 ]
}
```

## Tests

Five tests: the pinned hash, the strongest-algorithm rule, an attribute with no known algorithm, agreement of `sri.cjs` with the recorded Chrome run for every case, and a fresh Chrome run (skipped without `PLAYWRIGHT_CORE`).

## Limitations

- Chrome only; other browsers were not measured.
- Local HTTP origins; HTTPS, caching and service workers are not covered.
- The console messages in `expected_output.json` contain the random ports of the recorded run.
