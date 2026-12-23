"""Watch what anthropic 2.25.0 sends when a response stops at max_tokens. Author: Sandeep Belgavi.

No model is called. A local httpx2.MockTransport plays the Messages API: it answers a
synthetic help-desk request for Belgavi's Book Store in chunks, each chunk stopping at
max_tokens with an opaque token, until the last chunk ends the turn. The probe records
every request the SDK sends, with and without BetaAutoResumeMiddleware.
"""
import json

import httpx2 as httpx
from anthropic import Anthropic
from anthropic.lib.middleware import BetaAutoResumeMiddleware

PROMPT = 'Draft the reply for CASE-9530: a book order from Geetha arrived with two damaged copies.'
CHUNKS = ['Dear Geetha, thank you for telling us about the two damaged copies. ',
          'We have opened a replacement order for both books and a return label is attached. ',
          "The replacements leave our store tomorrow. Jenya, help desk of Belgavi's Book Store."]


def fake_api(chunks=CHUNKS, tokens=True, model='claude-opus-5-6'):
    """A MockTransport handler that serves one chunk per request and logs each request."""
    log = []

    def handle(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        n = len(log)
        last = n == len(chunks) - 1
        log.append({'beta': request.headers.get('anthropic-beta', ''), 'resumption': body.get('resumption'),
                    'roles': [m['role'] for m in body['messages']], 'max_tokens': body['max_tokens'],
                    'assistant_blocks': len(body['messages'][-1]['content']) if body['messages'][-1]['role'] == 'assistant' else 0})
        # Assumption of this stand-in: a token is offered only when the request enabled resumption.
        enabled = (body.get('resumption') or {}).get('type') == 'enabled'
        if last:
            details = {'type': 'end_turn'}
        else:
            offer = tokens and enabled
            details = {'type': 'max_tokens', 'resumption': {'type': 'available', 'token': f'tok-{n + 1}'} if offer else {'type': 'unavailable'}}
        msg = {'id': f'msg_{n + 1}', 'type': 'message', 'role': 'assistant', 'model': model,
               'content': [{'type': 'text', 'text': chunks[n]}],
               'stop_reason': 'end_turn' if last else 'max_tokens', 'stop_sequence': None, 'stop_details': details,
               'usage': {'input_tokens': 40 + 25 * n, 'output_tokens': 25}}
        return httpx.Response(200, json=msg, headers={'request-id': f'req_{n + 1}'})

    return handle, log


def run(middleware=None, chunks=CHUNKS, tokens=True, max_tokens=25):
    handle, log = fake_api(chunks, tokens)
    kw = {'middleware': [middleware]} if middleware else {}
    unused = '-'.join(['placeholder', 'only'])  # the stand-in never checks it
    client = Anthropic(api_key=unused, base_url='http://mock.local', max_retries=0,
                       http_client=httpx.Client(transport=httpx.MockTransport(handle)), **kw)
    msg = client.beta.messages.create(model='claude-opus-5-6', max_tokens=max_tokens,
                                      messages=[{'role': 'user', 'content': PROMPT}])
    text = ''.join(b.text for b in msg.content if b.type == 'text')
    return {'requests': len(log), 'stop_reason': msg.stop_reason, 'text_chars': len(text),
            'complete': text == ''.join(chunks), 'output_tokens': msg.usage.output_tokens,
            'input_tokens': msg.usage.input_tokens, 'log': log}


def main():
    plain = run()
    print('no middleware      ', {k: v for k, v in plain.items() if k != 'log'})
    for limit in (1, 3):
        r = run(BetaAutoResumeMiddleware(max_resumes=limit))
        print(f'max_resumes={limit}      ', {k: v for k, v in r.items() if k != 'log'})
    r = run(BetaAutoResumeMiddleware(max_resumes=3))
    for i, entry in enumerate(r['log'], 1):
        print(f'  request {i}', entry)
    u = run(BetaAutoResumeMiddleware(max_resumes=3), tokens=False)
    print('no token available ', {k: v for k, v in u.items() if k != 'log'})


if __name__ == '__main__':
    main()
