# Write, Write, Read Stalls on TCP: Nagle Meets Delayed ACK, and Where TCP_NODELAY Belongs

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Write, Write, Read Stalls on TCP: Nagle Meets Delayed ACK, and Where TCP_NODELAY Belongs* (https://aicassindra.com/blogs/networking/tcp_nagle_delayed_ack_stall.html).

`model.py` is the rule model behind the interactive lab: Nagle's algorithm (on, off as with TCP_NODELAY, or corked), a delayed-ACK receiver with an ACK-every-N rule and quick-ACK mode, fixed one-way delay, one request and one response, with every segment listed. `loopback_probe.py` times write-write-read round trips on loopback with and without TCP_NODELAY and with one coalesced write; `recorded_windows_loopback.json` is its output on Windows 11.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
python loopback_probe.py   # optional, measures this machine's loopback
```

## Expected output

`expected.json`: two small writes with Nagle and a 40 ms delayed ACK take 41 ms against 0.5 ms; TCP_NODELAY, one write or a cork take 0.5 ms; quick ACK 1 ms; a 200 ms timer 201 ms; a body of two full segments plus a remainder 1 ms (41 ms if the receiver ACKs every third segment); a 40 ms one-way link 200 ms against 80. On Windows loopback every mode had a median under 0.1 ms: the stall did not appear there.

## Limitations

A rule model, not a TCP stack; no loss, congestion or receive window. The loopback probe is one machine and one operating system. All data is synthetic. Views are my own and do not represent any employer, past or present.
