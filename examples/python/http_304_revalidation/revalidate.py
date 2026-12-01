"""What a cache does with a 304 Not Modified. Author: Sandeep Belgavi.

A local origin (http.server on 127.0.0.1) serves /catalog.json. Four client-side caches replay the same request
timeline against it over real HTTP (http.client); only the clock is simulated, sent to the origin as X-Sim-Time:

  replace        stores the 304 itself, so the next hit serves an empty body
  keep_old       keeps body and the OLD header fields, only resets the stored time
  merge_all      merges every 304 header field into the stored response, Content-Length included
  rfc9111        keeps the body, updates the stored header fields except Content-Length (RFC 9111 sections 3.2, 4.3.4)

The origin answers a matching If-None-Match with 304, a longer max-age and (like some servers) Content-Length: 0.
Standard library only. Synthetic catalogue data.
"""
from __future__ import annotations

import http.client
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

V1 = json.dumps({'catalogue': 'Belgavi\'s Book Store', 'edition': 1, 'titles': ['Atlas of Rivers', 'Bread at Home']}).encode()
V2 = json.dumps({'catalogue': 'Belgavi\'s Book Store', 'edition': 2, 'titles': ['Atlas of Rivers', 'Bread at Home', 'Clockwork Garden']}).encode()
PUBLISH_V2_AT = 65
TIMELINE = [0, 1, 3, 4, 10, 30, 61, 62, 70, 100]
POLICIES = ('replace', 'keep_old', 'merge_all', 'rfc9111')


def current(t):
    return (V2, '"cat-v2"') if t >= PUBLISH_V2_AT else (V1, '"cat-v1"')


class Origin(BaseHTTPRequestHandler):
    log = []

    def log_message(self, *args):
        pass

    def do_GET(self):
        t = int(self.headers['X-Sim-Time'])
        body, etag = current(t)
        if self.headers.get('If-None-Match') == etag:
            self.send_response(304)
            self.send_header('ETag', etag)
            self.send_header('Cache-Control', 'max-age=60')
            self.send_header('Content-Length', '0')
            self.end_headers()
            Origin.log.append((t, 304))
            return
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('ETag', etag)
        self.send_header('Cache-Control', 'max-age=2')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        Origin.log.append((t, 200))


def max_age(headers):
    m = re.search(r'max-age=(\d+)', headers.get('cache-control', ''))
    return int(m[1]) if m else 0


class Cache:
    def __init__(self, port, policy):
        self.port, self.policy, self.entry = port, policy, None
        self.stats = {'origin_requests': 0, 'conditional': 0, 'not_modified': 0, 'served_from_cache': 0, 'wrong_body': 0}

    def fetch(self, t):
        e = self.entry
        if e and t - e['stored_at'] < max_age(e['headers']):
            self.stats['served_from_cache'] += 1
            return self._serve(e), 'cache'
        conn = http.client.HTTPConnection('127.0.0.1', self.port, timeout=5)
        hdrs = {'X-Sim-Time': str(t)}
        if e and 'etag' in e['headers']:
            hdrs['If-None-Match'] = e['headers']['etag']
            self.stats['conditional'] += 1
        conn.request('GET', '/catalog.json', headers=hdrs)
        r = conn.getresponse()
        body = r.read()
        headers = {k.lower(): v for k, v in r.getheaders()}
        conn.close()
        self.stats['origin_requests'] += 1
        if r.status == 200:
            self.entry = {'status': 200, 'headers': headers, 'body': body, 'stored_at': t}
            return self._serve(self.entry), '200'
        self.stats['not_modified'] += 1
        if self.policy == 'replace':
            self.entry = {'status': 304, 'headers': headers, 'body': body, 'stored_at': t}
        elif self.policy == 'keep_old':
            e['stored_at'] = t
        else:
            for k, v in headers.items():
                if self.policy == 'rfc9111' and k == 'content-length':
                    continue
                e['headers'][k] = v
            e['stored_at'] = t
        return self._serve(self.entry), '304'

    def _serve(self, e):
        n = int(e['headers'].get('content-length', len(e['body'])))
        return e['body'][:n]   # a cache that trusts its stored Content-Length frames the body with it


def run():
    server = ThreadingHTTPServer(('127.0.0.1', 0), Origin)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    out = {}
    try:
        for policy in POLICIES:
            Origin.log = []
            c = Cache(server.server_address[1], policy)
            steps = []
            for t in TIMELINE:
                body, via = c.fetch(t)
                ok = body == current(t)[0]
                if not ok:
                    c.stats['wrong_body'] += 1
                steps.append({'t': t, 'via': via, 'bytes': len(body), 'correct': ok,
                              'stored_max_age': max_age(c.entry['headers'])})
            out[policy] = {'stats': c.stats, 'steps': steps, 'origin_log': list(Origin.log)}
    finally:
        server.shutdown()
        server.server_close()
    return out
