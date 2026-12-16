"""Measure coordinated omission against a real local HTTP server. Author: Sandeep Belgavi.

The server (127.0.0.1, an ephemeral port) answers in about 2 ms, except that every request
arriving during a one-second stall window waits until the window ends. Two clients run
against it for 10 s at an intended 100 requests per second:

- closed loop: one keep-alive connection, next request after the previous answer;
- open loop: a request is started at each scheduled time on a pool of threads, and its
  latency is measured from that scheduled time.

Usage: python co_probe.py [--json out.json]
Timings depend on the machine; the shape (how many slow samples each client records) is
what the probe demonstrates.
"""
import http.client, json, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from co_model import backfill, percentile

RATE, DURATION, STALL_AT, STALL_S = 100, 10.0, 5.0, 1.0
T0 = [0.0]


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def do_GET(self):
        now = time.perf_counter() - T0[0]
        if STALL_AT <= now < STALL_AT + STALL_S:
            time.sleep(STALL_AT + STALL_S - now)
        time.sleep(0.002)
        body = b'ok'
        self.send_response(200); self.send_header('Content-Length', '2'); self.end_headers(); self.wfile.write(body)

    def log_message(self, *a):
        pass


def closed_loop(port):
    conn = http.client.HTTPConnection('127.0.0.1', port)
    lat, gap, i = [], 1.0 / RATE, 0
    while True:
        scheduled = i * gap
        now = time.perf_counter() - T0[0]
        if now >= DURATION:
            break
        if now < scheduled:
            time.sleep(scheduled - now)
        sent = time.perf_counter()
        conn.request('GET', '/'); conn.getresponse().read()
        lat.append((time.perf_counter() - sent) * 1000)
        i = max(i + 1, int((time.perf_counter() - T0[0]) / gap))
    conn.close()
    return lat


def open_loop(port):
    lat, gap = [], 1.0 / RATE
    lock = threading.Lock()

    def one(scheduled):
        c = http.client.HTTPConnection('127.0.0.1', port)
        c.request('GET', '/'); c.getresponse().read(); c.close()
        with lock:
            lat.append((time.perf_counter() - T0[0] - scheduled) * 1000)

    with ThreadPoolExecutor(max_workers=256) as pool:
        for i in range(int(RATE * DURATION)):
            scheduled = i * gap
            now = time.perf_counter() - T0[0]
            if now < scheduled:
                time.sleep(scheduled - now)
            pool.submit(one, scheduled)
    return lat


def stats(values):
    return {'n': len(values), 'p50': round(percentile(values, 50), 1), 'p99': round(percentile(values, 99), 1),
            'p99.9': round(percentile(values, 99.9), 1), 'max': round(max(values), 1), 'over_100ms': sum(v > 100 for v in values)}


def run(kind):
    srv = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    T0[0] = time.perf_counter()
    lat = closed_loop(srv.server_port) if kind == 'closed' else open_loop(srv.server_port)
    srv.shutdown(); srv.server_close()
    return lat


if __name__ == '__main__':
    closed = run('closed')
    opened = run('open')
    out = {'closed_loop_from_send': stats(closed), 'closed_loop_backfilled': stats(backfill(closed, 1000.0 / RATE)),
           'open_loop_from_schedule': stats(opened)}
    for k, v in out.items():
        print(f'{k:26} {v}')
    if '--json' in sys.argv:
        with open(sys.argv[sys.argv.index('--json') + 1], 'w', encoding='utf-8') as f:
            json.dump(out, f, indent=1)
