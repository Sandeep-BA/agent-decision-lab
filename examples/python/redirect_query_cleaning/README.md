# redirect_query_cleaning

**Author: Sandeep Belgavi**

Companion to the guide *Prometheus 3.17.0: Path-Cleaning a Query String Turned /graph Into an Open Redirect* on aicassindra.com
(https://aicassindra.com/blogs/security/prometheus_3_17_graph_redirect_query_cleaning.html).

`redirect_join.py` ports the documented rules of Go's `path.Clean` to Python and models two ways to build a compatibility redirect:

- **vulnerable**: clean `prefix + "/query?" + raw_query` as one path, as Prometheus 3.16.0 did. The cleaner treats `?` as an ordinary character, so `..` segments in the query remove `query?` and climb out of the route prefix.
- **fixed**: split with `urlsplit`, clean only the path, then append the raw query unchanged, as 3.17.0 does.

It then resolves each `Location` the way a browser does for `http` and `https` (a backslash counts as a slash) and checks that the target keeps the request's scheme, host and port and stays under the prefix.

Files: redirect_join.py, test_redirect_join.py, recorded_locations.txt, expected_output.json.

## Prerequisites

Python 3.11 or newer; tested with CPython 3.13 on Windows. Standard library only.

## Run

```
python redirect_join.py
python -m unittest -v
```

## Expected results

| Query after `/graph?` | vulnerable Location | browser target | fixed Location |
| --- | --- | --- | --- |
| `g0.expr=up` | `/query?g0.expr=up` | same host | `/query?g0.expr=up` |
| `/../\evil.example` | `/\evil.example` | `http://evil.example` | `/query?/../\evil.example` |
| `/..//evil.example` | `/evil.example` | same host | `/query?/..//evil.example` |
| `g0.expr=a/../b` | `/b` | same host | `/query?g0.expr=a/../b` |
| `/../../x` | `/x` | same host | `/query?/../../x` |

With the route prefix `/prom`, the vulnerable join sends `/../../x` to `/x`, outside the prefix. Every fixed target is safe.

`recorded_locations.txt` holds the `Location` headers recorded on 13 December 2026 from the official Prometheus 3.16.0 and 3.17.0 `windows-amd64` builds (checked against each release's `sha256sums.txt`), started on loopback with an empty scrape configuration and queried with `curl --path-as-is`, with and without `--web.route-prefix=/prom`. The tests check that the two models reproduce all 20 recorded headers.

## Tests

Seven tests: recording complete, both models match both releases, the backslash host change, the prefix escape, all fixed targets safe, `path.Clean` rules, and `posixpath.normpath` keeping a leading `//` where Go's `path.Clean` collapses it.

## Limitations

- `browser_target` implements only the backslash rule of the WHATWG URL parser, not the full parser. Use a real browser or a WHATWG-conformant library for final checks.
- Percent-encoded variants (`%2e%2e`, `%5c`) and proxies that decode or merge slashes are not modelled; test them through your real request chain.
