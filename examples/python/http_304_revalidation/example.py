"""Replay the request timeline through the four caches and pin the result. Author: Sandeep Belgavi."""
import json
import sys
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import revalidate


def urllib_on_304():
    """What urllib.request does with a 304: it raises HTTPError, so a caller must catch it to reuse a body."""
    server = ThreadingHTTPServer(('127.0.0.1', 0), revalidate.Origin)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        req = urllib.request.Request(f'http://127.0.0.1:{server.server_address[1]}/catalog.json',
                                     headers={'X-Sim-Time': '5', 'If-None-Match': '"cat-v1"'})
        try:
            urllib.request.urlopen(req, timeout=5)
            return 'returned normally'
        except urllib.error.HTTPError as e:
            return f'raised HTTPError {e.code}, body {len(e.read())} bytes'
    finally:
        server.shutdown()
        server.server_close()


def build():
    out = {'caches': revalidate.run(), 'urllib': urllib_on_304(), 'python': sys.version.split()[0]}
    for v in out['caches'].values():
        v.pop('origin_log')
    return out


if __name__ == '__main__':
    result = build()
    for k, v in result['caches'].items():
        print(f"{k:10} {json.dumps(v['stats'])}")
    print('urllib.request on a 304:', result['urllib'])
    result.pop('python')
    with open('expected.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(result, f, indent=1)
        f.write('\n')
