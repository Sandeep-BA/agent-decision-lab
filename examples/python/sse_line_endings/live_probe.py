"""Probe: how a Python SSE client splits lines when a JSON payload carries U+2028 raw. Author: Sandeep Belgavi."""
import asyncio, importlib.metadata, json, sys
import httpx
import a2a
from a2a.client.transports.http_helpers import parse_sse_stream

TEXTS = {
    'U+2028': 'Return label for CASE-1042 second line',
    'U+2029': 'para one para two',
    'U+0085': 'next\x85line',
    'plain': 'nothing unusual',
}

def frame(text):
    # Same serialization as a2a.utils.json_utils.dumps: raw UTF-8, no \\u escapes.
    data = json.dumps({'kind': 'status-update', 'text': text}, ensure_ascii=False)
    return ('data: ' + data + '\n\n').encode('utf-8')

async def agen(body, chunk):
    size = chunk or len(body)
    for i in range(0, len(body), size):
        yield body[i:i + size]

async def parse(body, chunk):
    resp = httpx.Response(200, headers={'content-type': 'text/event-stream'}, content=agen(body, chunk))
    out = []
    async for name, data in parse_sse_stream(resp):
        try:
            out.append(('ok', json.loads(data)['text'] == json.loads(data)['text']))
        except json.JSONDecodeError as e:
            out.append(('json_error', str(e)[:60]))
    return out

async def lines(body):
    resp = httpx.Response(200, content=agen(body, None))
    return [l async for l in resp.aiter_lines()]

async def main():
    print('a2a-sdk', importlib.metadata.version('a2a-sdk'), 'httpx', httpx.__version__, 'python', sys.version.split()[0])
    for label, text in TEXTS.items():
        body = frame(text)
        print(label, 'splitlines parts:', len(('data: ' + text).splitlines()), '| aiter_lines:', len(await lines(body)),
              '| parse whole:', await parse(body, None), '| parse 7-byte chunks:', await parse(body, 7))
    # json.dumps default (ensure_ascii=True) escapes the separator, so the wire stays ASCII.
    print('ensure_ascii=True wire:', json.dumps({'t': TEXTS['U+2028']}))

asyncio.run(main())
