"""Measure when Server-Sent Events reach a client through a relay that buffers or compresses. Author: Sandeep Belgavi.

Everything runs on 127.0.0.1 with the standard library:
  origin  - emits N events, one every INTERVAL seconds, as text/event-stream
  relay   - reads the origin and forwards to the client in one of five modes
  client  - records the arrival time of each complete event
The relay is a small stand-in written for this measurement, not nginx or any real proxy. Its 'buffer' mode
forwards only when THRESHOLD bytes have accumulated or the origin finishes, which is how a proxy that buffers
responses behaves when the buffer is larger than the stream so far. The gzip modes use zlib for real.
"""
import http.client
import http.server
import socket
import threading
import time
import zlib

MODES = ('direct', 'passthrough', 'buffer', 'gzip', 'gzip_flush')


def event(i):
    return f'id: {i}\nevent: token\ndata: {{"i": {i}, "text": "word{i} "}}\n\n'.encode()


def origin_handler(n, interval):
    class H(http.server.BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def log_message(self, *a):
            pass

        def do_GET(self):
            self.send_response(200)
            self.send_header('Content-Type', 'text/event-stream')
            self.send_header('Cache-Control', 'no-cache')
            self.send_header('Transfer-Encoding', 'chunked')
            self.end_headers()
            for i in range(n):
                body = event(i)
                self.wfile.write(b'%x\r\n%s\r\n' % (len(body), body))
                self.wfile.flush()
                time.sleep(interval)
            self.wfile.write(b'0\r\n\r\n')
    return H


def relay_handler(origin_port, mode, threshold):
    class H(http.server.BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def log_message(self, *a):
            pass

        def chunk(self, data):
            if data:
                self.wfile.write(b'%x\r\n%s\r\n' % (len(data), data))
                self.wfile.flush()

        def do_GET(self):
            up = http.client.HTTPConnection('127.0.0.1', origin_port)
            up.request('GET', '/stream')
            resp = up.getresponse()
            self.send_response(200)
            self.send_header('Content-Type', 'text/event-stream')
            self.send_header('Transfer-Encoding', 'chunked')
            if mode.startswith('gzip'):
                self.send_header('Content-Encoding', 'gzip')
            self.end_headers()
            comp = zlib.compressobj(6, zlib.DEFLATED, 31)
            pending = b''
            while True:
                data = resp.read1(65536)
                if not data:
                    break
                if mode == 'passthrough':
                    self.chunk(data)
                elif mode == 'buffer':
                    pending += data
                    if len(pending) >= threshold:
                        self.chunk(pending)
                        pending = b''
                elif mode == 'gzip':
                    self.chunk(comp.compress(data))
                else:  # gzip_flush: compress, then flush the compressor at each event boundary
                    self.chunk(comp.compress(data) + comp.flush(zlib.Z_SYNC_FLUSH))
            if mode == 'buffer':
                self.chunk(pending)
            if mode.startswith('gzip'):
                self.chunk(comp.flush())
            self.wfile.write(b'0\r\n\r\n')
            up.close()
    return H


def serve(handler):
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def measure(mode, n=20, interval=0.1, threshold=4096):
    origin = serve(origin_handler(n, interval))
    relay = serve(relay_handler(origin.server_address[1], mode, threshold)) if mode != 'direct' else None
    port = relay.server_address[1] if relay else origin.server_address[1]
    conn = http.client.HTTPConnection('127.0.0.1', port)
    t0 = time.monotonic()
    conn.request('GET', '/stream')
    resp = conn.getresponse()
    gz = resp.getheader('Content-Encoding') == 'gzip'
    dec = zlib.decompressobj(31)
    buf, arrivals = b'', []
    while True:
        data = resp.read1(65536)
        if not data:
            break
        if gz:
            data = dec.decompress(data)
        buf += data
        while b'\n\n' in buf:
            _, buf = buf.split(b'\n\n', 1)
            arrivals.append(time.monotonic() - t0)
    conn.close()
    for s in (origin, relay):
        if s:
            s.shutdown()
            s.server_close()
    ideal = [i * interval for i in range(n)]
    lag = [a - b for a, b in zip(arrivals, ideal)]
    return {'mode': mode, 'events': len(arrivals), 'first_event_s': round(arrivals[0], 3) if arrivals else None,
            'median_lag_s': round(sorted(lag)[len(lag) // 2], 3) if lag else None,
            'max_lag_s': round(max(lag), 3) if lag else None,
            'bursts': len({round(a, 1) for a in arrivals})}
