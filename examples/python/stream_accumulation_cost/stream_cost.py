"""What it costs to drain a long text stream. Author: Sandeep Belgavi.

No provider is called. An in-process httpx2 transport replays a synthetic Responses API event stream.
"""
import argparse
import cProfile
import json
import pstats
import time
from importlib.metadata import version

import httpx2
from openai import OpenAI

WORD = 'book '


def body(deltas):
    """Server-sent events for one response whose text arrives in `deltas` pieces."""
    base = {'id': 'resp_1', 'object': 'response', 'created_at': 0, 'model': 'synthetic', 'output': [],
            'parallel_tool_calls': False, 'tool_choice': 'auto', 'tools': [], 'status': 'in_progress'}
    part = {'type': 'output_text', 'text': '', 'annotations': []}
    item = {'id': 'msg_1', 'type': 'message', 'role': 'assistant', 'status': 'in_progress', 'content': []}
    text = WORD * deltas
    full_part = {**part, 'text': text}
    full_item = {**item, 'status': 'completed', 'content': [full_part]}
    at = {'item_id': 'msg_1', 'output_index': 0, 'content_index': 0}
    events = [{'type': 'response.created', 'response': base},
              {'type': 'response.output_item.added', 'output_index': 0, 'item': item},
              {'type': 'response.content_part.added', **at, 'part': part}]
    events += [{'type': 'response.output_text.delta', **at, 'delta': WORD, 'logprobs': []} for _ in range(deltas)]
    events += [{'type': 'response.output_text.done', **at, 'text': text, 'logprobs': []},
               {'type': 'response.content_part.done', **at, 'part': full_part},
               {'type': 'response.output_item.done', 'output_index': 0, 'item': full_item},
               {'type': 'response.completed', 'response': {**base, 'status': 'completed', 'output': [full_item]}}]
    out = []
    for n, e in enumerate(events):
        e = {**e, 'sequence_number': n}
        out.append(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n")
    return [x.encode() for x in out]


def client(payload):
    # One event per network chunk, as a slow stream delivers them.
    reply = lambda request: httpx2.Response(200, headers={'content-type': 'text/event-stream'}, content=iter(payload))
    return OpenAI(api_key='offline', base_url='http://offline.test/v1', max_retries=0,
                  http_client=httpx2.Client(transport=httpx2.MockTransport(reply)))


def drain(payload):
    """Only the final response is wanted."""
    with client(payload).responses.stream(model='synthetic', input='x') as s:
        return s.get_final_response().output_text


def iterate(payload):
    """Every event is wanted, for example to update a screen."""
    with client(payload).responses.stream(model='synthetic', input='x') as s:
        for _ in s:
            pass
        return s.get_final_response().output_text


def raw(payload):
    """Plain event stream, with the text joined once at the end."""
    parts = []
    for e in client(payload).responses.create(model='synthetic', input='x', stream=True):
        if e.type == 'response.output_text.delta':
            parts.append(e.delta)
    return ''.join(parts)


class Holder:
    text = ''


def attribute_append(n):
    h = Holder()
    for _ in range(n):
        h.text += WORD
    return h.text


def list_join(n):
    parts = []
    for _ in range(n):
        parts.append(WORD)
    return ''.join(parts)


def best(fn, arg, want, repeat):
    t = []
    for _ in range(repeat):
        s = time.perf_counter()
        got = fn(arg)
        t.append(time.perf_counter() - s)
        assert got == want
    return min(t)


def calls(fn, payload):
    """Python function calls per run, and how often two costly functions ran. Does not depend on machine speed."""
    fn(payload)  # warm caches first
    pr = cProfile.Profile()
    pr.enable()
    fn(payload)
    pr.disable()
    st = pstats.Stats(pr)
    named = {k[2]: v[1] for k, v in st.stats.items() if k[2] == 'construct_type'}
    return st.total_calls, named.get('construct_type', 0)


def copied_bytes(deltas):
    """Characters copied when every append rebuilds the whole text."""
    return len(WORD) * deltas * (deltas + 1) // 2


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--sizes', default='1000,4000,16000,64000')
    a.add_argument('--repeat', type=int, default=3)
    a.add_argument('--calls', type=int, metavar='DELTAS', help='print call counts for one stream size instead of timings')
    args = a.parse_args()
    if args.calls:
        print('openai', version('openai'), 'deltas', args.calls)
        for f in (drain, iterate, raw):
            total, built = calls(f, body(args.calls))
            print(f'{f.__name__:8} python_calls={total} per_delta={total / args.calls:.0f} construct_type={built}')
        return
    sizes = [int(x) for x in args.sizes.split(',')]
    print('openai', version('openai'), 'best of', args.repeat, 'seconds')
    print(f"{'deltas':>8}" + ''.join(f'{f.__name__:>18}' for f in (drain, iterate, raw, attribute_append, list_join)))
    for n in sizes:
        p, want = body(n), WORD * n
        cells = [best(f, p, want, args.repeat) for f in (drain, iterate, raw)]
        cells += [best(f, n, want, args.repeat) for f in (attribute_append, list_join)]
        print(f'{n:>8}' + ''.join(f'{c:>18.3f}' for c in cells), flush=True)


if __name__ == '__main__':
    main()
