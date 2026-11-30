# Short-Lived Outbound Connections Exhaust Ephemeral Ports: TIME_WAIT, the Four-Tuple and Connection Reuse

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Short-Lived Outbound Connections Exhaust Ephemeral Ports: TIME_WAIT, the Four-Tuple and Connection Reuse* (https://aicassindra.com/blogs/networking/tcp_time_wait_ephemeral_port_exhaustion.html).

`example.py` computes the sustained new-connection ceiling from the Linux default port range (32768 to 60999) and 60 s TIME_WAIT, and sends 200 requests to a local HTTP server once with a new connection each time and once over one persistent connection, counting accepted connections on the server. `timewait_probe.py` produced `recorded_windows11_timewait.json`.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install. The tests open loopback connections only.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
python timewait_probe.py 58711 3000   # optional, counts TIME_WAIT with netstat
```

## Expected output

`expected.json`: 28,232 ports and 470.5 new connections per second; 200 connections accepted without reuse and 1 with reuse. The recording shows 2,981 client-side TIME_WAIT sockets right after 3,000 connections in 1.74 s on Windows 11.

## Limitations

Loopback on one machine. The Linux figures come from kernel documentation and source, not from a Linux run here. All data is synthetic. Views are my own and do not represent any employer, past or present.
