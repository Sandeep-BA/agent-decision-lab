"""What happens to a pooled keep-alive connection after something on the path times it out?
Author: Sandeep Belgavi.

Everything runs on 127.0.0.1: an origin that serves keep-alive responses and counts requests, and a relay in front
of it that imitates a middlebox with an idle timeout. Two relay behaviours:
  fin  - the relay closes both sides cleanly when a flow has been idle for IDLE_S (like a server keep-alive timeout)
  rst  - the relay silently forgets the idle flow; the next packet the client sends is answered with a reset
         (like a NAT or load balancer that dropped its state). The client sees nothing until it writes.
A urllib3 PoolManager sends a request, sleeps past the idle timeout, then sends a GET or a POST on the pooled
connection. The output records what the caller saw and how many requests reached the origin.

Usage: python probe.py [out.json]     (needs urllib3 from requirements.txt)
"""
import json
import socket
import struct
import sys
import threading
import time

import urllib3

IDLE_S = 0.6


class Origin(threading.Thread):
    """Minimal HTTP/1.1 origin: keep-alive, Content-Length bodies, counts every request it reads."""
    def __init__(self):
        super().__init__(daemon=True)
        self.sock = socket.create_server(('127.0.0.1', 0))
        self.port = self.sock.getsockname()[1]
        self.requests = []

    def run(self):
        while True:
            conn, _ = self.sock.accept()
            threading.Thread(target=self.serve, args=(conn,), daemon=True).start()

    def serve(self, conn):
        buf = b''
        with conn:
            while True:
                while b'\r\n\r\n' not in buf:
                    try:
                        data = conn.recv(65536)
                    except OSError:              # the relay reset the upstream side
                        return
                    if not data:
                        return
                    buf += data
                head, buf = buf.split(b'\r\n\r\n', 1)
                lines = head.decode('latin-1').split('\r\n')
                length = 0
                for line in lines[1:]:
                    if line.lower().startswith('content-length:'):
                        length = int(line.split(':', 1)[1])
                while len(buf) < length:
                    buf += conn.recv(65536)
                body, buf = buf[:length], buf[length:]
                self.requests.append(lines[0] + (' ' + body.decode() if body else ''))
                payload = json.dumps({'served': len(self.requests)}).encode()
                conn.sendall(b'HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nConnection: keep-alive\r\n'
                             b'Content-Length: ' + str(len(payload)).encode() + b'\r\n\r\n' + payload)


class Relay(threading.Thread):
    """Forwards client bytes to the origin; applies an idle timeout per flow."""
    def __init__(self, origin_port, mode):
        super().__init__(daemon=True)
        self.sock = socket.create_server(('127.0.0.1', 0))
        self.port = self.sock.getsockname()[1]
        self.origin_port, self.mode = origin_port, mode
        self.flows = 0

    def run(self):
        while True:
            client, _ = self.sock.accept()
            self.flows += 1
            threading.Thread(target=self.flow, args=(client,), daemon=True).start()

    def flow(self, client):
        upstream = socket.create_connection(('127.0.0.1', self.origin_port))
        last = [time.monotonic()]
        dead = threading.Event()

        def pump_back():
            try:
                while not dead.is_set():
                    data = upstream.recv(65536)
                    if not data:
                        break
                    last[0] = time.monotonic()
                    client.sendall(data)
            except OSError:
                pass

        threading.Thread(target=pump_back, daemon=True).start()
        client.settimeout(0.05)
        while True:
            try:
                data = client.recv(65536)
            except socket.timeout:
                if time.monotonic() - last[0] > IDLE_S and not dead.is_set():
                    dead.set()
                    upstream.close()
                    if self.mode == 'fin':
                        client.close()          # clean FIN to the client
                        return
                continue
            except OSError:
                return
            if not data:
                upstream.close()
                client.close()
                return
            if dead.is_set():                   # rst mode: state is gone, answer the next packet with a reset
                client.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack('ii', 1, 0))
                client.close()
                return
            last[0] = time.monotonic()
            upstream.sendall(data)


def scenario(mode, method, retries, pool_idle_s=None):
    origin = Origin()
    origin.start()
    relay = Relay(origin.port, mode)
    relay.start()
    pm = urllib3.PoolManager(retries=retries)
    url = f'http://127.0.0.1:{relay.port}/orders/BB-1401/status'
    first = pm.request('GET', url, timeout=2.0)
    opened = time.monotonic()
    time.sleep(IDLE_S * 2)
    if pool_idle_s is not None and time.monotonic() - opened > pool_idle_s:
        pm.clear()                              # client-side max idle shorter than the path's idle timeout
    try:
        body = b'{"order": "BB-1401", "note": "gift wrap"}' if method == 'POST' else None
        r = pm.request(method, url, body=body, timeout=2.0, headers={'Content-Type': 'application/json'} if body else None)
        outcome = {'status': r.status, 'body': json.loads(r.data)}
    except urllib3.exceptions.HTTPError as e:
        outcome = {'error': type(e).__name__, 'reason': type(getattr(e, 'reason', None)).__name__}
    time.sleep(0.1)
    return {'relay_mode': mode, 'second_method': method, 'retries': str(retries), 'client_max_idle_s': pool_idle_s,
            'first_status': first.status, 'second': outcome, 'requests_reaching_origin': len(origin.requests),
            'connections_opened': relay.flows}


def run():
    out = {'urllib3': urllib3.__version__, 'python': sys.version.split()[0], 'idle_timeout_s': IDLE_S, 'scenarios': []}
    for mode, method, retries, idle in [('fin', 'GET', 0, None), ('fin', 'POST', 0, None),
                                        ('rst', 'GET', 0, None), ('rst', 'POST', 0, None),
                                        ('rst', 'GET', urllib3.Retry(total=3), None), ('rst', 'POST', urllib3.Retry(total=3), None),
                                        ('rst', 'POST', 0, IDLE_S / 2)]:
        out['scenarios'].append(scenario(mode, method, retries, idle))
    return out


if __name__ == '__main__':
    result = run()
    text = json.dumps(result, indent=2)
    print(text)
    if len(sys.argv) > 1:
        with open(sys.argv[1], 'w', encoding='utf-8', newline='\n') as f:
            f.write(text + '\n')
