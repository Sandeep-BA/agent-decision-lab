"""An auth check and a handler that read the same body differently. Author: Sandeep Belgavi.

A synthetic help-desk gateway. Each key may use a fixed set of models. No model is called and nothing leaves the process.
"""
import json
from urllib.parse import parse_qs

KEYS = {'key-desk': {'models': {'small'}}, 'key-lead': {'models': {'small', 'large'}}}


class Rejected(Exception):
    def __init__(self, status, code):
        super().__init__(code)
        self.status, self.code = status, code


def media_type(headers):
    return headers.get('content-type', '').split(';')[0].strip().lower()


def auth_reads(headers, body):
    """The auth layer trusts the header."""
    if media_type(headers) == 'application/json':
        return json.loads(body)
    if media_type(headers) == 'application/x-www-form-urlencoded':
        return {k: v[-1] for k, v in parse_qs(body.decode('utf-8', 'replace')).items()}
    return {}


def handler_reads(headers, body):
    """The handler ignores the header and tries JSON. json.loads also detects UTF-16 and UTF-32."""
    return json.loads(body)


def authorize(key, request):
    if key not in KEYS:
        raise Rejected(401, 'unknown_key')
    model = request.get('model')
    if model is not None and model not in KEYS[key]['models']:
        raise Rejected(403, 'model_not_allowed')


def split_parsing(key, headers, body):
    """Two parsers, two answers."""
    authorize(key, auth_reads(headers, body))
    return handler_reads(headers, body)['model']


def no_duplicates(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise Rejected(400, 'duplicate_field')
        out[k] = v
    return out


def parse_once(headers, body):
    """One strict parser. Its result is the only request anyone sees."""
    if media_type(headers) != 'application/json':
        raise Rejected(415, 'unsupported_media_type')
    try:
        request = json.loads(body.decode('utf-8'), object_pairs_hook=no_duplicates)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise Rejected(400, 'invalid_json') from None
    if not isinstance(request, dict) or not isinstance(request.get('model'), str):
        raise Rejected(400, 'model_required')
    return request


def single_parse(key, headers, body):
    request = parse_once(headers, body)
    authorize(key, request)
    return request['model']


JSON = {'content-type': 'application/json'}
LARGE = b'{"model": "large", "input": "summarise CASE-310"}'
CASES = [
    ('JSON, allowed model', JSON, b'{"model": "small"}'),
    ('JSON, refused model', JSON, LARGE),
    ('JSON with charset parameter', {'content-type': 'Application/JSON; charset=utf-8'}, LARGE),
    ('text/plain label', {'content-type': 'text/plain'}, LARGE),
    ('no Content-Type', {}, LARGE),
    ('form label on a JSON body', {'content-type': 'application/x-www-form-urlencoded'}, LARGE),
    ('vendor +json label', {'content-type': 'application/vnd.store+json'}, LARGE),
    ('UTF-16 body, text/plain label', {'content-type': 'text/plain'}, LARGE.decode().encode('utf-16')),
    ('duplicate model field', JSON, b'{"model": "large", "model": "small"}'),
]


def outcome(fn, key, headers, body):
    try:
        return f'served {fn(key, headers, body)}'
    except Rejected as e:
        return f'{e.status} {e.code}'


def main():
    print(f"{'request from key-desk (small only)':36}{'two parsers':24}one strict parser")
    for name, h, b in CASES:
        print(f"{name:36}{outcome(split_parsing, 'key-desk', h, b):24}{outcome(single_parse, 'key-desk', h, b)}")


if __name__ == '__main__':
    main()
