# forwarded_for_resolution

**Author: Sandeep Belgavi**

Companion to the guide *X-Forwarded-For: Which Entry Is the Client* on aicassindra.com
(https://aicassindra.com/blogs/networking/x_forwarded_for_trusted_proxy_hops.html).

`resolver.py` sends one synthetic request through a chosen proxy path (CDN and load balancer, load balancer only, or direct) with optional invented `X-Forwarded-For` entries and resolves the client address with five strategies: socket peer, strict hop count (werkzeug ProxyFix), clamped hop count (Express), trusted address list (uvicorn, Express) and trust everything. `probe_frameworks.py` and `probe_express.cjs` measure the frameworks; `measured_python.json` and `measured_express.json` are their outputs. `vectors.json` holds 900 inputs the interactive lab must reproduce.

All data is synthetic (Belgavi's Book Store). No secrets are needed: `.env.example` is empty on purpose.

Files: resolver.py, probe_frameworks.py, probe_express.cjs, measured_python.json, measured_express.json, vectors.json, test_resolver.py, expected_output.txt, requirements.txt, package.json, package-lock.json, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13.5 on Windows 11. The probes need werkzeug 3.1.9 and uvicorn 0.58.0 (requirements.txt), and Node.js 20 or newer with Express 5.3.0 (package.json). Requests are built in process; nothing is sent.

## Run

```
python resolver.py
python -m unittest -v
pip install -r requirements.txt
python probe_frameworks.py > measured_python.json
npm ci
node probe_express.cjs > measured_express.json
```

## Expected output

```
honest               203.0.113.50, 198.51.100.7                   peer 10.0.0.5      peer=proxy address (load balancer); count_clamp=true client; count_strict=true client; trusted_list=true client; trust_all=true client
spoofed first entry  192.0.2.66, 203.0.113.50, 198.51.100.7       peer 10.0.0.5      peer=proxy address (load balancer); count_clamp=true client; count_strict=true client; trusted_list=true client; trust_all=spoofed
direct to the app    192.0.2.66                                   peer 203.0.113.50  peer=true client; count_clamp=spoofed; count_strict=true client; trusted_list=true client; trust_all=spoofed
CDN bypassed         192.0.2.66, 203.0.113.50                     peer 10.0.0.5      peer=proxy address (load balancer); count_clamp=spoofed; count_strict=spoofed; trusted_list=true client; trust_all=spoofed
```

## Tests

Ten tests: versions, header shapes, werkzeug, uvicorn and Express agreement with the model on every measured cell, the strict and clamped difference, outcomes, roles, the 900 shared vectors and invalid input.

## Limitations

- IPv4 documentation addresses only; ports, IPv6, the Forwarded header and header merging are left out.
- The Express probe calls req.ip on synthetic request objects, the same code path as a real request, without a socket.
