"""A loopback reverse proxy in front of an echo backend, applying the before or after header logic.

Author: Sandeep Belgavi. Standard library only. The proxy treats every request as coming from one synthetic user.
Usage: python proxy_stub.py --mode after --user geetha --app by-name   then:
       curl -H "Argocd-User-Groups: refunds-approvers" http://127.0.0.1:18080/
"""
import argparse, http.client, http.server, json, threading
from header_model import APPS, USERS, prepare_after, prepare_before


class Echo(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps({k: self.headers.get_all(k) for k in dict.fromkeys(self.headers.keys()) if k.lower().startswith('argocd-')}, indent=1).encode()
        self.send_response(200); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)

    def log_message(self, *a):
        pass


def make_proxy(backend_port, mode, user, app):
    prepare = prepare_after if mode == 'after' else prepare_before

    class Proxy(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            incoming = {}
            for k in dict.fromkeys(self.headers.keys()):
                incoming[k] = self.headers.get_all(k)
            out = prepare(incoming, USERS[user], APPS[app])
            conn = http.client.HTTPConnection('127.0.0.1', backend_port, timeout=5)
            conn.putrequest('GET', self.path, skip_host=True, skip_accept_encoding=True)
            for k, values in out.items():
                for v in values:
                    conn.putheader(k, v)
            conn.endheaders()
            resp = conn.getresponse(); body = resp.read(); conn.close()
            self.send_response(resp.status); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)

        def log_message(self, *a):
            pass
    return Proxy


def start(mode, user, app, port=0):
    """Start echo backend and proxy on loopback; returns (proxy_server, backend_server)."""
    backend = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Echo)
    proxy = http.server.ThreadingHTTPServer(('127.0.0.1', port), make_proxy(backend.server_address[1], mode, user, app))
    for s in (backend, proxy):
        threading.Thread(target=s.serve_forever, daemon=True).start()
    return proxy, backend


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', choices=['before', 'after'], default='after')
    ap.add_argument('--user', choices=sorted(USERS), default='geetha')
    ap.add_argument('--app', choices=sorted(APPS), default='by-name')
    ap.add_argument('--port', type=int, default=18080)
    a = ap.parse_args()
    proxy, backend = start(a.mode, a.user, a.app, a.port)
    print(f'proxy ({a.mode}, user {a.user}, app {a.app}) on http://127.0.0.1:{proxy.server_address[1]}/ ; Ctrl+C to stop')
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        pass
