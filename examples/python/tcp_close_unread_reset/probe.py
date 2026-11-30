"""What the client sees when a server closes a TCP socket that still holds unread request bytes.

Author: Sandeep Belgavi. Standard library only. Runs a loopback server and client in one process.
A synthetic upload (a book-cover image of N bytes) is sent to a server that answers early with
413 and then closes in one of four ways. Results depend on the operating system's TCP stack;
run it on the platform you deploy to.
"""
from __future__ import annotations

import socket
import struct
import threading
import time

RESPONSE = b'HTTP/1.1 413 Content Too Large\r\nContent-Length: 0\r\nConnection: close\r\n\r\n'
HEADER = b'POST /covers HTTP/1.1\r\nHost: shop.example\r\nContent-Length: %d\r\n\r\n'
MODES = ('read_all_then_close', 'close_with_unread', 'linger_zero', 'lingering_close')


def _server(listener: socket.socket, mode: str, drain_timeout: float, ready: threading.Event, done: dict) -> None:
    ready.set()
    conn, _ = listener.accept()
    with conn:
        data = b''
        while b'\r\n\r\n' not in data:
            data += conn.recv(4096)
        length = int(data.split(b'Content-Length: ')[1].split(b'\r\n')[0])
        body = len(data.split(b'\r\n\r\n', 1)[1])
        if mode == 'read_all_then_close':
            while body < length:
                chunk = conn.recv(65536)
                if not chunk:
                    break
                body += len(chunk)
        conn.sendall(RESPONSE)
        if mode == 'linger_zero':
            conn.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack('ii', 1, 0))
        elif mode == 'lingering_close':
            conn.shutdown(socket.SHUT_WR)          # send FIN after the response
            conn.settimeout(drain_timeout)
            deadline = time.monotonic() + drain_timeout
            try:
                while time.monotonic() < deadline:  # read and discard until the client stops
                    if not conn.recv(65536):
                        break
            except (socket.timeout, OSError):
                pass
        done['server_body_bytes_read'] = body
    # leaving the with-block calls close()


def trial(mode: str, body_bytes: int, client_pause: float = 0.05, drain_timeout: float = 2.0) -> dict:
    """One upload. The client sends the header and as much body as the server accepts, then reads."""
    assert mode in MODES
    listener = socket.socket()
    listener.bind(('127.0.0.1', 0))
    listener.listen(1)
    ready, done = threading.Event(), {}
    t = threading.Thread(target=_server, args=(listener, mode, drain_timeout, ready, done), daemon=True)
    t.start()
    ready.wait()
    client = socket.create_connection(listener.getsockname())
    client.settimeout(5)
    outcome = {'mode': mode, 'body_bytes': body_bytes}
    sent = 0
    try:
        client.sendall(HEADER % body_bytes)
        piece = b'x' * 65536
        while sent < body_bytes:
            n = client.send(piece[:min(65536, body_bytes - sent)])
            sent += n
        outcome['send'] = 'complete'
    except OSError as exc:
        outcome['send'] = type(exc).__name__
    outcome['body_bytes_sent'] = sent
    time.sleep(client_pause)  # the server has answered and closed by now
    received = b''
    try:
        while True:
            chunk = client.recv(65536)
            if not chunk:
                break
            received += chunk
        outcome['read'] = 'eof'
    except OSError as exc:
        outcome['read'] = type(exc).__name__
    outcome['got_response'] = received.startswith(b'HTTP/1.1 413')
    client.close()
    t.join(5)
    listener.close()
    outcome['server_body_bytes_read'] = done.get('server_body_bytes_read')
    return outcome


def summary(mode: str, body_bytes: int, trials: int = 20) -> dict:
    results = [trial(mode, body_bytes) for _ in range(trials)]
    return {'mode': mode, 'body_bytes': body_bytes, 'trials': trials,
            'response_read': sum(r['got_response'] for r in results),
            'reset_on_read': sum(r['read'] == 'ConnectionResetError' for r in results),
            'send_failed': sum(r['send'] != 'complete' for r in results)}


def stable(row: dict) -> dict:
    """The fields that do not depend on timing: how many trials read the 413 response."""
    return {k: row[k] for k in ('mode', 'body_bytes', 'trials', 'response_read')}
