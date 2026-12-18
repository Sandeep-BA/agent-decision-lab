# tls_handshake_deadline

**Author: Sandeep Belgavi**

Companion to the guide *Traefik 3.8.3 Bounds the TLS Handshake on TCP Routers With the Entry Point readTimeout* on aicassindra.com
(https://aicassindra.com/blogs/networking/traefik_3_8_3_tcp_router_tls_handshake_timeout.html).

`handshake_probe.py` runs a small threaded TLS-terminating listener on loopback (the role of a TCP router with TLS termination) and connects five stalled clients, which send a real ClientHello and then go silent, plus one healthy client. With no handshake deadline every stalled client keeps a worker stuck; with a 0.5 second deadline they are all released.

Files: handshake_probe.py, test_handshake_probe.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13 on Windows 11. The openssl command-line tool on PATH, used to create a throwaway self-signed certificate at run time (nothing is committed). Loopback only.

## Run

```
python handshake_probe.py
python handshake_probe.py --json
python -m unittest -v
```

## Expected output

```
deadline=0.0  healthy='ok CASE-4103' stuck_after_1.5s=5/5 timeouts=0 first_timeout_at=None
deadline=0.5  healthy='ok CASE-4103' stuck_after_1.5s=0/5 timeouts=5 first_timeout_at=0.54
```

## Tests

Two tests: without a deadline stalled handshakes hold every worker; with a deadline every stalled worker is freed between the deadline and the end of the window, and the healthy client is served in both cases.

## Limitations

- This is not Traefik. It demonstrates the mechanism Traefik 3.8.3 bounds; Traefik itself was not run.
- One thread per connection makes the cost visible; event-loop servers pay in file descriptors and memory instead.
- Timings are wall clock.
