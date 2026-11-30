"""A minimal raw-socket client that sends request headers with `Expect: 100-continue` and reports what the server
says before any body byte is sent. Author: Sandeep Belgavi. Standard library only; no curl needed.

This is the client half of RFC 9110 section 10.1.1: send the headers, wait a bounded time for an interim or final
response, then either send the body (100 Continue or timeout) or stop (a final status such as 413).
"""
import socket
import time


def first_response(port, body_len, wait_s=0.3, expect=True):
    """Return (status_line or None, seconds waited) for the headers of a POST of body_len bytes."""
    head = (f'POST /upload HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nContent-Type: application/octet-stream\r\n'
            f'Content-Length: {body_len}\r\n' + ('Expect: 100-continue\r\n' if expect else '') + '\r\n').encode()
    with socket.create_connection(('127.0.0.1', port), timeout=5) as s:
        s.sendall(head)
        s.settimeout(wait_s)
        t0 = time.perf_counter()
        try:
            data = s.recv(200)
        except socket.timeout:
            return None, round(time.perf_counter() - t0, 2)
        line = data.split(b'\r\n', 1)[0].decode('latin-1')
        return line, round(time.perf_counter() - t0, 2)


def interim_answers(wait_s=0.3, body_len=2 * 1024 * 1024):
    """What each server mode answers to the headers alone. Deterministic apart from the bounded wait."""
    from servers import MODES, start
    out = {}
    for mode in MODES:
        srv, _ = start(mode)
        try:
            line, _waited = first_response(srv.server_address[1], body_len, wait_s)
            out[mode] = line or f'nothing within {wait_s} s'
        finally:
            srv.shutdown()
            srv.server_close()
    return out
