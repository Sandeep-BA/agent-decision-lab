"""Rule model of a browser reading a credentialed cross-origin response. Author: Sandeep Belgavi.

The API is https://api.bookstore.example. The server picks Access-Control-Allow-Origin with one of five
policies; the browser decides whether cookies go out (SameSite) and whether script may read the response
(the Fetch standard CORS check, section 4.10, plus the preflight method and header checks).
The interactive lab at aicassindra.com runs a JavaScript port of these exact rules.
"""
from __future__ import annotations

import re

API_SITE = 'bookstore.example'
TRUSTED = ('https://shop.bookstore.example', 'https://help.bookstore.example')
SAFE_METHODS = ('GET', 'HEAD', 'POST')
POLICIES = ('reflect', 'suffix', 'regex', 'exact', 'wildcard')

PRESETS = {
    'reflect_none': {'fields': {'policy': 'reflect', 'credentials': 'on', 'sameSite': 'None', 'allowNull': 'off', 'vary': 'on', 'cache': 'off',
                                'allowlist': 'https://shop.bookstore.example\nhttps://help.bookstore.example', 'allowMethods': 'GET, POST', 'allowHeaders': 'Content-Type'},
                     'events': 'https://shop.bookstore.example GET include\nhttps://evil.example GET include'},
    'reflect_lax': {'fields': {'policy': 'reflect', 'credentials': 'on', 'sameSite': 'Lax', 'allowNull': 'off', 'vary': 'on', 'cache': 'off',
                               'allowlist': 'https://shop.bookstore.example\nhttps://help.bookstore.example', 'allowMethods': 'GET, POST', 'allowHeaders': 'Content-Type'},
                    'events': 'https://evil.example GET include\nhttps://old-promo.bookstore.example GET include'},
    'suffix': {'fields': {'policy': 'suffix', 'credentials': 'on', 'sameSite': 'None', 'allowNull': 'off', 'vary': 'on', 'cache': 'off',
                          'allowlist': 'bookstore.example', 'allowMethods': 'GET, POST', 'allowHeaders': 'Content-Type'},
               'events': 'https://shop.bookstore.example GET include\nhttps://evilbookstore.example GET include\nhttps://evil.example GET include'},
    'regex': {'fields': {'policy': 'regex', 'credentials': 'on', 'sameSite': 'None', 'allowNull': 'off', 'vary': 'on', 'cache': 'off',
                         'allowlist': r'https://(shop|help)\.bookstore\.example', 'allowMethods': 'GET, POST', 'allowHeaders': 'Content-Type'},
              'events': 'https://help.bookstore.example GET include\nhttps://shop.bookstore.example.evil.example GET include'},
    'null_allowed': {'fields': {'policy': 'exact', 'credentials': 'on', 'sameSite': 'None', 'allowNull': 'on', 'vary': 'on', 'cache': 'off',
                                'allowlist': 'https://shop.bookstore.example\nhttps://help.bookstore.example', 'allowMethods': 'GET, POST', 'allowHeaders': 'Content-Type'},
                     'events': 'https://shop.bookstore.example GET include\nnull GET include'},
    'wildcard_creds': {'fields': {'policy': 'wildcard', 'credentials': 'on', 'sameSite': 'None', 'allowNull': 'off', 'vary': 'on', 'cache': 'off',
                                  'allowlist': '', 'allowMethods': 'GET, POST', 'allowHeaders': 'Content-Type'},
                       'events': 'https://shop.bookstore.example GET include\nhttps://shop.bookstore.example GET omit\nhttps://evil.example GET omit'},
    'exact': {'fields': {'policy': 'exact', 'credentials': 'on', 'sameSite': 'None', 'allowNull': 'off', 'vary': 'on', 'cache': 'off',
                         'allowlist': 'https://shop.bookstore.example\nhttps://help.bookstore.example', 'allowMethods': 'GET, POST', 'allowHeaders': 'Content-Type'},
              'events': 'https://shop.bookstore.example GET include\nhttps://help.bookstore.example GET include\nhttps://evil.example GET include\nnull GET include\nhttps://evilbookstore.example GET include'},
    'preflight': {'fields': {'policy': 'exact', 'credentials': 'on', 'sameSite': 'None', 'allowNull': 'off', 'vary': 'on', 'cache': 'off',
                             'allowlist': 'https://shop.bookstore.example\nhttps://help.bookstore.example', 'allowMethods': 'GET, POST', 'allowHeaders': 'Content-Type'},
                  'events': 'https://help.bookstore.example PATCH include X-Case-Id\nhttps://help.bookstore.example GET include X-Case-Id\nhttps://evil.example PATCH include X-Case-Id'},
    'cache_novary': {'fields': {'policy': 'exact', 'credentials': 'on', 'sameSite': 'None', 'allowNull': 'off', 'vary': 'off', 'cache': 'on',
                                'allowlist': 'https://shop.bookstore.example\nhttps://help.bookstore.example', 'allowMethods': 'GET, POST', 'allowHeaders': 'Content-Type'},
                     'events': 'https://shop.bookstore.example GET include\nhttps://help.bookstore.example GET include\nhttps://help.bookstore.example GET include'},
}


def _lines(text):
    out = []
    for i, raw in enumerate(str(text or '').splitlines(), 1):
        s = raw.strip()
        if s and not s.startswith('#'):
            out.append((s, i))
    return out


def _site(origin):
    """Registrable domain for this model: the last two host labels; 'null' has no site."""
    if origin == 'null':
        return None
    host = origin.split('://', 1)[1].split(':')[0]
    return '.'.join(host.split('.')[-2:])


def _parse_requests(text):
    reqs = []
    for line, n in _lines(text):
        p = line.split()
        if len(p) not in (3, 4):
            raise ValueError(f'Line {n}: expected "<origin> <METHOD> include|omit [Header-Name]"')
        origin, method, cred = p[0], p[1], p[2]
        if origin != 'null' and not re.fullmatch(r'https?://[a-z0-9.-]+(:\d+)?', origin):
            raise ValueError(f'Line {n}: origin must be null or scheme://host')
        if not re.fullmatch(r'[A-Z]+', method):
            raise ValueError(f'Line {n}: method must be upper-case letters')
        if cred not in ('include', 'omit'):
            raise ValueError(f'Line {n}: credentials must be include or omit')
        header = p[3] if len(p) == 4 else ''
        if header and not re.fullmatch(r'[A-Za-z][A-Za-z0-9-]*', header):
            raise ValueError(f'Line {n}: header name must be letters, digits and hyphens')
        reqs.append({'origin': origin, 'method': method, 'cred': cred, 'header': header})
    if not reqs:
        raise ValueError('Enter at least one request')
    if len(reqs) > 50:
        raise ValueError('At most 50 requests')
    return reqs


def _csv(text):
    return [x.strip() for x in str(text or '').split(',') if x.strip()]


def _server_acao(policy, origin, allow, allow_null):
    """The Access-Control-Allow-Origin value the server sends, or None for no header."""
    if policy == 'wildcard':
        return '*'
    if policy == 'reflect':
        return origin
    if origin == 'null':
        return 'null' if allow_null else None
    if policy == 'exact':
        return origin if origin in allow else None
    if policy == 'suffix':
        return origin if any(origin.endswith(s) for s in allow) else None
    if policy == 'regex':
        return origin if any(re.search(s, origin) for s in allow) else None
    raise ValueError('policy must be one of ' + ', '.join(POLICIES))


def _cors_check(acao, acac, origin, cred):
    """Fetch standard 4.10, CORS check."""
    if acao is None:
        return False, 'no Access-Control-Allow-Origin'
    if cred != 'include' and acao == '*':
        return True, 'wildcard without credentials'
    if acao != origin:
        return False, 'Allow-Origin ' + acao + ' does not equal the request origin' if acao != '*' else 'wildcard is not allowed with credentials'
    if cred != 'include':
        return True, 'origin matches'
    if acac:
        return True, 'origin matches and Allow-Credentials is true'
    return False, 'credentials need Access-Control-Allow-Credentials: true'


def cors(p):
    policy = p['policy']
    if policy not in POLICIES:
        raise ValueError('policy must be one of ' + ', '.join(POLICIES))
    for k, vals in (('credentials', ('on', 'off')), ('allowNull', ('on', 'off')), ('vary', ('on', 'off')), ('cache', ('on', 'off')),
                    ('sameSite', ('None', 'Lax', 'Strict'))):
        if p[k] not in vals:
            raise ValueError(k + ' must be ' + ' or '.join(vals))
    allow = [x for x, _ in _lines(p['allowlist'])]
    if policy == 'regex':
        for a in allow:
            try:
                re.compile(a)
            except re.error:
                raise ValueError('allowlist line is not a valid regular expression: ' + a)
    if policy in ('exact', 'suffix', 'regex') and not allow:
        raise ValueError('this policy needs at least one allowlist line')
    methods = [m.upper() for m in _csv(p['allowMethods'])]
    headers = [h.lower() for h in _csv(p['allowHeaders'])]
    reqs = _parse_requests(p['requests'])
    acac = p['credentials'] == 'on'
    allow_null = p['allowNull'] == 'on'
    rows, trace = [], []
    m = {'requests': len(reqs), 'readable': 0, 'untrustedReadsWithCookie': 0, 'trustedBlocked': 0, 'preflights': 0, 'cookiesSent': 0}
    trace.append(f"Setup: policy {policy}, Allow-Credentials {'true' if acac else 'absent'}, SameSite={p['sameSite']}, null origin {'allowed' if allow_null else 'not listed'}, "
                 f"Vary: Origin {p['vary']}, shared cache {p['cache']}, allowed methods {', '.join(methods) or 'none'}, allowed headers {', '.join(headers) or 'none'}; {len(reqs)} requests.")
    cached = None
    for i, r in enumerate(reqs, 1):
        o = r['origin']
        same_site = _site(o) == API_SITE
        trusted = o in TRUSTED
        cookie = r['cred'] == 'include' and (p['sameSite'] == 'None' or same_site)
        needs_pre = r['method'] not in SAFE_METHODS or bool(r['header'])
        acao = _server_acao(policy, o, allow, allow_null)
        pre = '-'
        ok = True
        why = ''
        if needs_pre:
            m['preflights'] += 1
            pok, pwhy = _cors_check(acao, acac, o, r['cred'])
            if pok and r['method'] not in SAFE_METHODS and r['method'] not in methods:
                pok, pwhy = False, r['method'] + ' is not in Access-Control-Allow-Methods'
            if pok and r['header'] and r['header'].lower() not in headers:
                pok, pwhy = False, r['header'] + ' is not in Access-Control-Allow-Headers'
            pre = 'pass' if pok else 'fail'
            if not pok:
                ok, why = False, 'preflight failed: ' + pwhy
                cookie = False
        served = acao
        from_cache = False
        if ok and p['cache'] == 'on':
            if cached is not None and (p['vary'] == 'off' or cached[0] == o):
                served, from_cache = cached[1], True
            else:
                cached = (o, acao)
        if ok:
            ok, why = _cors_check(served, acac, o, r['cred'])
        if cookie:
            m['cookiesSent'] += 1
        if ok:
            m['readable'] += 1
        if ok and cookie and not trusted:
            m['untrustedReadsWithCookie'] += 1
        if not ok and trusted:
            m['trustedBlocked'] += 1
        if ok and cookie and not trusted:
            outcome = 'LEAK: script on this origin reads the signed-in response'
        elif ok and cookie:
            outcome = 'read with cookie (intended)'
        elif ok:
            outcome = 'read, no cookie (anonymous response)'
        elif trusted:
            outcome = 'blocked: trusted page broken'
        else:
            outcome = 'blocked'
        rows.append({'n': i, 'origin': o, 'method': r['method'] + (' +' + r['header'] if r['header'] else ''), 'cookie': 'sent' if cookie else 'not sent',
                     'preflight': pre, 'allowOrigin': (served if served is not None else 'none') + (' (cached)' if from_cache else ''), 'outcome': outcome})
        site_word = 'same-site' if same_site else 'cross-site'
        trace.append(f"Request {i}: {o} {r['method']}{' with ' + r['header'] if r['header'] else ''}, credentials {r['cred']}, {site_word}"
                     f"{', trusted' if trusted else ', not trusted'}. Cookie {'sent' if cookie else 'not sent'}"
                     f"{' (SameSite=' + p['sameSite'] + ' blocks it cross-site)' if r['cred'] == 'include' and not cookie and pre != 'fail' else ''}. "
                     f"{'Preflight ' + pre + '. ' if needs_pre else ''}Server Allow-Origin: {acao if acao is not None else 'none'}"
                     f"{'; cache served ' + str(served) if from_cache else ''}. {why}. Result: {outcome}.")
    if m['untrustedReadsWithCookie']:
        verdict = 'data exposed to untrusted origins'
    elif m['trustedBlocked']:
        verdict = 'safe but breaks trusted pages'
    else:
        verdict = 'safe for these requests'
    m['verdict'] = verdict
    trace.append(f"Summary: {m['readable']} of {m['requests']} responses readable, {m['untrustedReadsWithCookie']} read by untrusted origins with the user's cookie, "
                 f"{m['trustedBlocked']} trusted requests blocked, {m['preflights']} preflights. Verdict: {verdict}.")
    return {'rows': rows, 'metrics': m, 'trace': trace}


def preset(name):
    pr = PRESETS[name]
    return cors(dict(pr['fields'], requests=pr['events']))
