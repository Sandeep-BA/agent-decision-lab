"""Probe what messages.parse() returns for falsy structured answers. Author: Sandeep Belgavi.

No network call is made: an in-process mock transport answers every request with a
canned Messages API body whose text block holds the answer. Run it once per installed
anthropic version, e.g. in two venvs pinned to 2.18.0 and 2.19.0.

Usage: python sdk_probe.py
"""
import json
import anthropic

try:
    import httpx2 as httpx  # the SDK's HTTP library in the 2.x line used here
except ImportError:  # older SDKs use httpx
    import httpx

CASES = [('[]', list[int]), ('[]', list[str]), ('0', int), ('false', bool), ('""', str), ('[3]', list[int]), ('7', int)]
MESSAGE = {'id': 'msg_probe', 'type': 'message', 'role': 'assistant', 'model': 'claude-sonnet-5-5',
           'stop_reason': 'end_turn', 'stop_sequence': None,
           'usage': {'input_tokens': 10, 'output_tokens': 2}}


def run():
    rows = []
    for text, fmt in CASES:
        def handler(request, text=text):
            return httpx.Response(200, json={**MESSAGE, 'content': [{'type': 'text', 'text': text}]})
        client = anthropic.Anthropic(api_key='probe-' + 'not-a-key', http_client=httpx.Client(transport=httpx.MockTransport(handler)))
        msg = client.messages.parse(model='claude-sonnet-5-5', max_tokens=64,
                                    messages=[{'role': 'user', 'content': 'synthetic probe'}], output_format=fmt)
        block = msg.content[0].parsed_output
        rows.append({'text': text, 'format': getattr(fmt, '__name__', str(fmt)) if not hasattr(fmt, '__args__') else str(fmt),
                     'block_parsed_output': block, 'message_parsed_output': msg.parsed_output})
    return rows


if __name__ == '__main__':
    print('anthropic', anthropic.__version__)
    for r in run():
        print(f"{r['text']:>6} as {r['format']:<14} block={r['block_parsed_output']!r:<8} message.parsed_output={r['message_parsed_output']!r}")
