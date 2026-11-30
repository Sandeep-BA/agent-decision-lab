"""Three customers open /account through one shared cache, under seven header and CDN settings. Author: Sandeep Belgavi.

Run: python example.py   (prints JSON matching expected.json)
"""
import json
from cache import Response, Settings, SharedCache

USERS = [('geetha', 'session=g1'), ('jenya', 'session=j7'), ('tanishka', 'session=t3'), ('geetha', 'session=g1')]


def origin_with(headers, set_cookie=False):
    def origin(path, req):
        who = (req.get('Cookie') or req.get('Authorization') or '').split('=')[-1] or None
        owner = {'g1': 'geetha', 'j7': 'jenya', 't3': 'tanishka'}.get(who)
        h = dict(headers)
        if set_cookie:
            h['Set-Cookie'] = 'cart=' + str(owner) + '; Path=/; HttpOnly'
        return Response(owner, h)
    return origin


SCENARIOS = {
    'max_age_for_browsers': ({'Cache-Control': 'max-age=60'}, Settings(), False, 'Cookie'),
    'private': ({'Cache-Control': 'private, max-age=60'}, Settings(), False, 'Cookie'),
    'no_store': ({'Cache-Control': 'no-store'}, Settings(), False, 'Cookie'),
    'vary_cookie': ({'Cache-Control': 'max-age=60', 'Vary': 'Cookie'}, Settings(), False, 'Cookie'),
    'private_but_cdn_min_ttl_300': ({'Cache-Control': 'private, max-age=60'}, Settings(min_ttl=300), False, 'Cookie'),
    'authorization_header': ({'Cache-Control': 'max-age=60'}, Settings(), False, 'Authorization'),
    'authorization_with_public': ({'Cache-Control': 'public, max-age=60'}, Settings(), False, 'Authorization'),
    'set_cookie_on_cacheable_page': ({'Cache-Control': 'max-age=60'}, Settings(), True, 'Cookie'),
    'cookie_in_cache_key': ({'Cache-Control': 'max-age=60'}, Settings(key_headers=('Cookie',)), False, 'Cookie'),
}


def run(name):
    headers, settings, set_cookie, carrier = SCENARIOS[name]
    cache, origin = SharedCache(settings), origin_with(headers, set_cookie)
    rows = []
    for t, (user, cred) in enumerate(USERS):
        req = {'Cookie': cred} if carrier == 'Cookie' else {'Authorization': 'Bearer ' + cred}
        resp, status, why = cache.get('/account', req, t * 10, origin)
        rows.append({'t_s': t * 10, 'user': user, 'cache': status, 'page_belongs_to': resp.owner,
                     'leak': resp.owner not in (None, user), 'set_cookie_for': resp.headers.get('Set-Cookie', '').split(';')[0] or None, 'note': why})
    return {'response_headers': headers, 'rows': rows, 'leaks': sum(r['leak'] for r in rows), 'hits': sum(r['cache'] == 'hit' for r in rows)}


if __name__ == '__main__':
    print(json.dumps({n: run(n) for n in SCENARIOS}, indent=1))
