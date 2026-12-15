# alt_svc_cache_rules

**Author: Sandeep Belgavi**

Companion to the guide *Micronaut 5.3.2 Follows Alt-Svc to HTTP/3: Fallback Rules and What a Blocked UDP Path Costs* on aicassindra.com
(https://aicassindra.com/blogs/networking/micronaut_5_3_2_alt_svc_http3_fallback.html) and to the lab *Alt-Svc client cache: HTTP/3 discovery and TCP fallback*
(https://aicassindra.com/labs/networking/alt_svc_client_cache.html).

`alt_svc_cache.py` models the client-side rules that Micronaut core 5.3.2 documents for `follow-alt-svc` and implements in `AltSvcCache` (pull request 14593):

- the first request to an HTTPS origin goes over TCP; a response's `Alt-Svc` header replaces what is known for the origin;
- `ma` defaults to one day, is capped at seven days and counts from the response `Age`; `Alt-Svc: clear` removes the entry;
- an alternative on another host is ignored unless other hosts are allowed;
- a QUIC connect that gets no answer within min(connect timeout, 3 s) sends the request over TCP and skips the alternative for 5 minutes, twice as long after each further failure, up to a day.

It is a model of the rules, not Micronaut code, and it opens no sockets. The lab's JavaScript model implements the same rules; the two were compared over 6,912 input combinations with no differences.

Files: alt_svc_cache.py, test_alt_svc_cache.py, expected_output.json, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13.5 on Windows 11. Standard library only.

## Run

```
python alt_svc_cache.py
python alt_svc_cache.py --json
python -m unittest -v
```

## Expected results

24 requests, 10 minutes apart, alternative `h3=":443"`:

| Scenario | Outcome | HTTP/3 | TCP | Fallbacks | Added wait |
| --- | --- | --- | --- | --- | --- |
| UDP blocked from request 6 (default) | fallback_delays | 4 | 20 | 6 | 18,000 ms |
| UDP open | http3_used | 23 | 1 | 0 | 0 |
| Alternative on another host | tcp_only | 0 | 24 | 0 | 0 |
| Same, other hosts allowed | http3_used | 23 | 1 | 0 | 0 |
| `ma=0` | tcp_only | 0 | 24 | 0 | 0 |
| First response only, `ma=3600`, `Age: 600` | http3_used | 4 | 20 | 0 | 0 |
| `Alt-Svc: clear` on response 5 | http3_used | 22 | 2 | 0 | 0 |
| Connect timeout 10 s, UDP blocked from 6 | fallback_delays | 4 | 20 | 6 | 18,000 ms |

In the default scenario, requests 6, 7, 8, 10, 14 and 22 wait for QUIC and fall back; the skips are 5, 10, 20, 40, 80 and 160 minutes.

## Tests

Ten tests: the recorded scenarios, the fallback sequence and skip lengths, the open path, the three-second cap, the other-host opt-in, `Age` against `ma`, the seven-day cap, header parsing, the one-day skip limit, and invariants over a grid.

## Limitations

- One origin. The real cache holds up to 1,024 origins.
- A blocked path is a QUIC connect that never answers, the slowest failure; a refused port fails faster.
- Not modelled: `421 Misdirected Request`, streams that break after the connection is up, proxies, WebSocket and `Upgrade` requests, hostname verifiers, and the replay rule for an identical header with a lower `Age`.
- The header parser handles the common `h3="host:port"; ma=N` forms only.
