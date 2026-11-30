"""Ephemeral port budget and connection reuse on loopback. Author: Sandeep Belgavi.

budget(): the sustained new-connection ceiling to one destination (port range / TIME_WAIT seconds).
compare(): 200 requests to a local HTTP server, one connection each versus one persistent connection;
the server counts accepted connections. Loopback only, standard library. Run: python example.py
"""
import http.client
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LINUX_RANGE = (32768, 60999)     # kernel ip-sysctl documentation default
LINUX_TIME_WAIT_S = 60            # TCP_TIMEWAIT_LEN in include/net/tcp.h


def budget(low=LINUX_RANGE[0], high=LINUX_RANGE[1], time_wait_s=LINUX_TIME_WAIT_S):
    ports = high - low + 1
    return {'ports': ports, 'time_wait_s': time_wait_s, 'max_new_connections_per_s': round(ports / time_wait_s, 1)}


def seconds_until_exhausted(rate_per_s, ports):
    return round(ports / rate_per_s, 1)


class Counting(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self):
        super().__init__(('127.0.0.1', 0), Handler)
        self.accepted = 0

    def get_request(self):
        req = super().get_request()
        self.accepted += 1
        return req


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *a):
        pass

    def do_GET(self):
        body = b'{"price_cents": 1299}'
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def compare(n=200):
    out = {}
    for mode in ('new_connection_each', 'persistent'):
        srv = Counting()
        t = threading.Thread(target=srv.serve_forever, daemon=True); t.start()
        host = f'127.0.0.1:{srv.server_address[1]}'
        statuses = []
        if mode == 'persistent':
            conn = http.client.HTTPConnection(host, timeout=5)
            for i in range(n):
                conn.request('GET', f'/price/978013468599{i % 10}')
                r = conn.getresponse(); r.read(); statuses.append(r.status)
            conn.close()
        else:
            for i in range(n):
                conn = http.client.HTTPConnection(host, timeout=5)
                conn.request('GET', f'/price/978013468599{i % 10}')
                r = conn.getresponse(); r.read(); statuses.append(r.status)
                conn.close()
        srv.shutdown(); srv.server_close()
        out[mode] = {'requests': n, 'ok': statuses.count(200), 'connections_accepted': srv.accepted}
    return out


def summary():
    b = budget()
    return {'linux_default': b, 'windows_16384_ports_at_1700_new_per_s_exhausted_after_s': seconds_until_exhausted(1700, 16384),
            'loopback': compare()}


if __name__ == '__main__':
    print(json.dumps(summary(), indent=1))
