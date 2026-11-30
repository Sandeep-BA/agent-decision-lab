"""Measure write-write-read round trips on loopback with and without TCP_NODELAY. Author: Sandeep Belgavi.
Standard library only. The server reads a 2-part request (a 40-byte header, then a 60-byte body) and answers
with 20 bytes; the client sends the parts as two send() calls, or as one, and waits for the answer.
Prints JSON with median and maximum milliseconds per mode. Results depend on the OS and its loopback path.
"""
import json, platform, socket, statistics, sys, threading, time

HEADER, BODY, REPLY, ROUNDS = b'H' * 40, b'B' * 60, b'R' * 20, 40


def server(listener):
    while True:
        conn, _ = listener.accept()
        with conn:
            while True:
                need, got = len(HEADER) + len(BODY), b''
                while len(got) < need:
                    chunk = conn.recv(need - len(got))
                    if not chunk:
                        break
                    got += chunk
                if len(got) < need:
                    break
                conn.sendall(REPLY)


def run(mode):
    c = socket.create_connection(listener.getsockname())
    if mode == 'two_writes_nodelay':
        c.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    times = []
    for _ in range(ROUNDS):
        t0 = time.perf_counter()
        if mode == 'one_write':
            c.sendall(HEADER + BODY)
        else:
            c.sendall(HEADER)
            c.sendall(BODY)
        got = b''
        while len(got) < len(REPLY):
            got += c.recv(64)
        times.append((time.perf_counter() - t0) * 1000)
    c.close()
    return {'median_ms': round(statistics.median(times), 3), 'max_ms': round(max(times), 3), 'rounds': ROUNDS}


listener = socket.socket()
listener.bind(('127.0.0.1', 0))
listener.listen()
threading.Thread(target=server, args=(listener,), daemon=True).start()
out = {'platform': platform.platform(), 'python': sys.version.split()[0]}
for m in ('two_writes', 'two_writes_nodelay', 'one_write'):
    out[m] = run(m)
print(json.dumps(out, indent=2))
