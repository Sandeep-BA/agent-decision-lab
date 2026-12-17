# clienthello_size_probe

**Author: Sandeep Belgavi**

Companion to the guide *Post-Quantum Key Shares Make the TLS ClientHello Span Two Packets: Measured With OpenSSL 3.5* on aicassindra.com
(https://aicassindra.com/blogs/networking/tls_hybrid_mlkem_clienthello_size.html).

`clienthello.js` starts a raw TCP listener on 127.0.0.1, lets Node's TLS client connect to it, records
the first record the client sends and closes; no real server or network is involved. `parse_clienthello.py`
decodes recorded ClientHellos, reports the record size, key shares and SNI, and counts the TCP segments
needed at a given MSS. `captured_clienthellos.json` holds records captured with Node 24.24.0 (OpenSSL 3.5.10)
and Node 22.17.0 (OpenSSL 3.0.16).

Files: clienthello.js, parse_clienthello.py, test_parse_clienthello.py, captured_clienthellos.json, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer (recorded with 3.13.5). Node.js 24 (OpenSSL 3.5) to capture hybrid key shares; Node 22 captures only classic groups. Standard library only.

## Run

```
node clienthello.js
node clienthello.js node24_default node24_x25519_only
python parse_clienthello.py
python parse_clienthello.py --mss 1220
python -m unittest -v
```

## Expected output

```
node24_default        1595 bytes, 2 segment(s) at MSS 1460, shares [('X25519MLKEM768', 1216), ('X25519', 32)]
node24_x25519_only     361 bytes, 1 segment(s) at MSS 1460, shares [('X25519', 32)]
node22_default         376 bytes, 1 segment(s) at MSS 1460, shares [('X25519', 32)]
```

## Tests

Six tests, all passing on Python 3.13.5: the Node 24 default record is 1595 bytes with a 1216-byte hybrid share, classic-only records are small, segment counts at MSS 1460, the hybrid share size matches FIPS 203 plus X25519, SNI is present, and non-ClientHello bytes are rejected.

## Limitations

- Sizes depend on the client library, its version and options such as SNI length and session tickets.
- Segment counts assume one record per TCP send and no TCP options beyond the MSS.
- Browsers and other TLS stacks build different ClientHellos; measure your own clients.
