"""Measure which X-Forwarded-For entry werkzeug ProxyFix and uvicorn ProxyHeadersMiddleware report as the client.
Author: Sandeep Belgavi. Run: pip install -r requirements.txt, then python probe_frameworks.py > measured_python.json
Addresses are documentation ranges; requests are built in process and nothing is sent."""
import asyncio, json
from importlib.metadata import version
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.test import Client
from werkzeug.wrappers import Request, Response
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

CLIENT, CDN, LB = '203.0.113.50', '198.51.100.7', '10.0.0.5'
SCENARIOS = {
    # header value as the app receives it, socket peer
    'honest, two proxies': (f'{CLIENT}, {CDN}', LB),
    'spoofed first entry, two proxies': (f'192.0.2.66, {CLIENT}, {CDN}', LB),
    'direct to app, spoofed header': ('192.0.2.66', CLIENT),
    'one proxy only (CDN bypassed to LB)': (f'192.0.2.66, {CLIENT}', LB),
}

@Request.application
def wsgi(req):
    return Response(req.remote_addr or '')

def werkzeug_ip(header, peer, x_for):
    app = ProxyFix(wsgi, x_for=x_for) if x_for else wsgi
    return Client(app).get('/', headers={'X-Forwarded-For': header}, environ_base={'REMOTE_ADDR': peer}).get_data(as_text=True)

async def asgi(scope, receive, send):
    ip = scope['client'][0] if scope.get('client') else ''
    await send({'type': 'http.response.start', 'status': 200, 'headers': []})
    await send({'type': 'http.response.body', 'body': ip.encode()})

def uvicorn_ip(header, peer, trusted):
    mw = ProxyHeadersMiddleware(asgi, trusted_hosts=trusted)
    body = []
    async def run():
        scope = {'type': 'http', 'scheme': 'http', 'client': (peer, 50000), 'headers': [(b'x-forwarded-for', header.encode())]}
        async def receive(): return {'type': 'http.request', 'body': b''}
        async def send(m):
            if m['type'] == 'http.response.body': body.append(m['body'].decode())
        await mw(scope, receive, send)
    asyncio.run(run())
    return body[0]

out = {'versions': {p: version(p) for p in ('werkzeug', 'uvicorn')}, 'rows': []}
for name, (hdr, peer) in SCENARIOS.items():
    row = {'scenario': name, 'header': hdr, 'peer': peer}
    for n in (0, 1, 2, 3):
        row[f'werkzeug x_for={n}'] = werkzeug_ip(hdr, peer, n)
    for label, trusted in (('127.0.0.1', '127.0.0.1'), ('LB only', LB), ('LB and CDN', f'{LB},{CDN}'), ('*', '*')):
        row[f'uvicorn trusted={label}'] = uvicorn_ip(hdr, peer, trusted)
    out['rows'].append(row)
print(json.dumps(out, indent=1))
