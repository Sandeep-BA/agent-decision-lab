"""A TLS-terminating TCP listener with and without a handshake deadline.

Author: Sandeep Belgavi. Companion to the aicassindra.com guide on Traefik 3.8.3 and TLS handshakes on TCP routers.

A small threaded server terminates TLS for a raw TCP service (the role of a Traefik TCP router with TLS
termination). Clients of two kinds connect:
  * healthy: completes the handshake and sends one line;
  * stalled: sends a real ClientHello (so a proxy that peeks at the first bytes for SNI is satisfied) and then
    never sends its second flight.
The server either waits on the handshake forever (deadline 0, the TCP-router behaviour before the fix) or
bounds it with a socket timeout. The probe counts how many server workers are still stuck in a handshake at
the end of an observation window and when each stalled handshake ended.

Local loopback only. The certificate is generated at run time with the openssl CLI and deleted afterwards.
"""
from __future__ import annotations

import argparse
import json
import shutil
import socket
import ssl
import subprocess
import tempfile
import threading
import time
from pathlib import Path

SNI = 'helpdesk.bookstore.test'


def make_cert(d: Path) -> tuple[Path, Path]:
    if not shutil.which('openssl'):
        raise RuntimeError('openssl CLI not found on PATH')
    key, cert = d / 'key.pem', d / 'cert.pem'
    subprocess.run(['openssl', 'req', '-x509', '-newkey', 'ec', '-pkeyopt', 'ec_paramgen_curve:P-256', '-nodes',
                    '-keyout', str(key), '-out', str(cert), '-days', '1', '-subj', '/CN=' + SNI],
                   check=True, capture_output=True)
    return cert, key


class Listener:
    """Accepts connections and runs each handshake in its own worker thread."""

    def __init__(self, cert: Path, key: Path, deadline: float):
        self.ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.ctx.load_cert_chain(cert, key)
        self.deadline = deadline
        self.sock = socket.create_server(('127.0.0.1', 0))
        self.port = self.sock.getsockname()[1]
        self.t0 = time.monotonic()
        self.events: list[tuple[str, float]] = []
        self.in_handshake = 0
        self.lock = threading.Lock()
        threading.Thread(target=self._accept, daemon=True).start()

    def _accept(self):
        while True:
            try:
                raw, _ = self.sock.accept()
            except OSError:
                return
            threading.Thread(target=self._serve, args=(raw,), daemon=True).start()

    def _serve(self, raw: socket.socket):
        raw.settimeout(self.deadline if self.deadline > 0 else None)
        conn = self.ctx.wrap_socket(raw, server_side=True, do_handshake_on_connect=False)
        with self.lock:
            self.in_handshake += 1
        try:
            conn.do_handshake()
            outcome = 'handshake_ok'
        except (socket.timeout, TimeoutError):
            outcome = 'handshake_timeout'
        except (ssl.SSLError, OSError):
            outcome = 'handshake_error'
        with self.lock:
            self.in_handshake -= 1
            self.events.append((outcome, round(time.monotonic() - self.t0, 2)))
        if outcome == 'handshake_ok':
            try:
                conn.settimeout(2)
                line = conn.recv(64)
                conn.sendall(b'ok ' + line)
            except OSError:
                pass
        conn.close()

    def close(self):
        self.sock.close()


def healthy_client(port: int) -> bytes:
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    with socket.create_connection(('127.0.0.1', port), timeout=3) as raw:
        with ctx.wrap_socket(raw, server_hostname=SNI) as s:
            s.sendall(b'CASE-4103\n')
            return s.recv(64)


def stalled_client(port: int) -> socket.socket:
    """Send a genuine ClientHello, then go silent. The socket is returned so it stays open."""
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    inc, out = ssl.MemoryBIO(), ssl.MemoryBIO()
    obj = ctx.wrap_bio(inc, out, server_hostname=SNI)
    try:
        obj.do_handshake()
    except ssl.SSLWantReadError:
        pass
    raw = socket.create_connection(('127.0.0.1', port), timeout=3)
    raw.sendall(out.read())
    return raw


def run(deadline: float, stalled: int = 5, window: float = 1.5) -> dict:
    with tempfile.TemporaryDirectory(prefix='tls-probe-') as tmp:
        cert, key = make_cert(Path(tmp))
        srv = Listener(cert, key, deadline)
        held = [stalled_client(srv.port) for _ in range(stalled)]
        reply = healthy_client(srv.port)
        time.sleep(window)
        with srv.lock:
            stuck = srv.in_handshake
            events = list(srv.events)
        for s in held:
            s.close()
        srv.close()
    timeouts = sorted(t for kind, t in events if kind == 'handshake_timeout')
    return {
        'deadline_s': deadline,
        'stalled_clients': stalled,
        'healthy_reply': reply.decode().strip(),
        'workers_stuck_in_handshake_after_window': stuck,
        'stalled_handshakes_ended_at_s': timeouts,
        'window_s': window,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args()
    rows = [run(0.0), run(0.5)]
    if args.json:
        print(json.dumps(rows, indent=1))
        return
    for r in rows:
        ended = r['stalled_handshakes_ended_at_s']
        print(f"deadline={r['deadline_s']:<4} healthy='{r['healthy_reply']}' "
              f"stuck_after_{r['window_s']}s={r['workers_stuck_in_handshake_after_window']}/{r['stalled_clients']} "
              f"timeouts={len(ended)} first_timeout_at={ended[0] if ended else None}")


if __name__ == '__main__':
    main()
