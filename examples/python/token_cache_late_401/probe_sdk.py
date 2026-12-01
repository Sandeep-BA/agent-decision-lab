"""Measure how anthropic 2.14.0 and 2.15.0 handle a 401 with a token cache.

Author: Sandeep Belgavi. Synthetic local probe: a fake API on 127.0.0.1, no real
provider is called. Run with each venv's python; prints one JSON line.
"""
import json, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import anthropic
from anthropic.lib.credentials import AccessToken

STATE = {'valid': set(), 'minted': [], 'seen': [], 'delay': {}}
LOCK = threading.Lock()


class Api(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        auth = self.headers.get('Authorization', '')
        tag = self.headers.get('X-Probe', '')
        tok = auth.removeprefix('Bearer ')
        with LOCK:
            ok = tok in STATE['valid']
            STATE['seen'].append((tag, tok, 200 if ok else 401))
            delay = STATE['delay'].pop(tag, 0)
        time.sleep(delay)
        body = json.dumps({'ok': ok}).encode()
        self.send_response(200 if ok else 401)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def provider(force_refresh: bool = False) -> AccessToken:
    # Each call mints a new token and, like a rotating issuer, revokes the previous one.
    with LOCK:
        n = len(STATE['minted']) + 1
        tok = f'tok-{n}'
        STATE['minted'].append((tok, force_refresh))
        STATE['valid'] = {tok}
    return AccessToken(token=tok, expires_at=int(time.time()) + 3600)


def client(port, retries):
    return anthropic.Anthropic(credentials=provider, base_url=f'http://127.0.0.1:{port}', max_retries=retries)


def call(c, tag):
    try:
        c.get('/v1/probe', cast_to=object, options={'headers': {'X-Probe': tag}})
        return 200
    except anthropic.AuthenticationError:
        return 401


def reset():
    STATE.update(valid=set(), minted=[], seen=[], delay={})


def late_401(port):
    """Two requests carry the same revoked token; the second 401 arrives 0.6 s late."""
    reset()
    c = client(port, 2)
    call(c, 'prime')                      # caches tok-1
    with LOCK:
        STATE['valid'] = set()            # issuer revokes tok-1
        STATE['delay']['slow'] = 0.6
    res = {}
    t = threading.Thread(target=lambda: res.__setitem__('slow', call(c, 'slow')))
    t.start(); time.sleep(0.1)
    res['fast'] = call(c, 'fast')
    t.join()
    after = call(c, 'after')
    return {'results': res, 'after': after, 'provider_calls': len(STATE['minted']),
            'minted': STATE['minted'], 'trace': STATE['seen']}


def no_retry(port):
    """max_retries=0: does a 401 still drop the cached token for the next call?"""
    reset()
    c = client(port, 0)
    first = call(c, 'first')              # tok-1 valid
    with LOCK:
        STATE['valid'] = set()            # revoked
    second = call(c, 'second')            # 401
    third = call(c, 'third')
    return {'first': first, 'second': second, 'third': third, 'provider_calls': len(STATE['minted']),
            'trace': STATE['seen']}


if __name__ == '__main__':
    srv = ThreadingHTTPServer(('127.0.0.1', 0), Api)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    out = {'anthropic': anthropic.__version__, 'python': sys.version.split()[0],
           'late_401': late_401(port), 'no_retry': no_retry(port)}
    srv.shutdown()
    print(json.dumps(out))
