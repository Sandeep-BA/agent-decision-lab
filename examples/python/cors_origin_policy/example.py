"""The guide's server-side CORS policy: exact allowlist, Vary: Origin, preflight. Author: Sandeep Belgavi.

`cors_headers` is what an API at https://api.bookstore.example would run per request. `model.py` is the
browser-side rule model behind the interactive lab. Run: python example.py
"""
from __future__ import annotations

import json
import model

ALLOWED_ORIGINS = frozenset({'https://shop.bookstore.example', 'https://help.bookstore.example'})
ALLOWED_METHODS = ('GET', 'POST', 'PATCH')
ALLOWED_HEADERS = ('content-type', 'x-case-id')
MAX_AGE_S = 600


def cors_headers(origin, method, preflight_headers='', is_preflight=False):
    """Response headers to add. Never echoes an origin that is not listed exactly; always varies on Origin."""
    h = {'Vary': 'Origin'}
    if origin is None or origin not in ALLOWED_ORIGINS:      # 'null' and look-alikes are simply not in the set
        return h
    h['Access-Control-Allow-Origin'] = origin
    h['Access-Control-Allow-Credentials'] = 'true'
    if is_preflight:
        asked = [x.strip().lower() for x in preflight_headers.split(',') if x.strip()]
        if method.upper() not in ALLOWED_METHODS or any(x not in ALLOWED_HEADERS for x in asked):
            return {'Vary': 'Origin'}                        # refuse the whole preflight
        h['Access-Control-Allow-Methods'] = ', '.join(ALLOWED_METHODS)
        h['Access-Control-Allow-Headers'] = ', '.join(ALLOWED_HEADERS)
        h['Access-Control-Max-Age'] = str(MAX_AGE_S)
        h['Vary'] = 'Origin, Access-Control-Request-Method, Access-Control-Request-Headers'
    return h


def demo():
    probes = [('https://help.bookstore.example', 'GET', '', False), ('https://evil.example', 'GET', '', False), ('null', 'GET', '', False),
              ('https://evilbookstore.example', 'GET', '', False), ('https://help.bookstore.example', 'PATCH', 'X-Case-Id', True),
              ('https://help.bookstore.example', 'DELETE', '', True)]
    out = {'server': [{'origin': o, 'method': m, 'preflight': p, 'headers': cors_headers(o, m, hd, p)} for o, m, hd, p in probes]}
    out['lab_presets'] = {k: model.preset(k)['metrics'] for k in model.PRESETS}
    return out


if __name__ == '__main__':
    print(json.dumps(demo(), indent=2))
