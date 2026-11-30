"""A shared HTTP cache reduced to the RFC 9111 rules that decide personalised-page leaks. Author: Sandeep Belgavi.

Implements, for GET and status 200 only: the storage conditions of RFC 9111 section 3 for a shared
cache (no-store, private, Authorization and section 3.5, explicit freshness or heuristic
cacheability), freshness from s-maxage over max-age, Vary matching (section 4.1, including Vary: *),
and two deployment settings real CDNs expose: which request headers form the cache key, and a
minimum TTL that overrides the origin (CloudFront documents that a minimum TTL above 0 caches objects
even when the origin sends no-cache, no-store or private). Not implemented: validation, heuristic
freshness lifetimes, Expires, Age arithmetic beyond whole seconds, stale content.
"""
from dataclasses import dataclass, field


def directives(cache_control):
    out = {}
    for part in (cache_control or '').split(','):
        part = part.strip().lower()
        if not part:
            continue
        name, _, value = part.partition('=')
        out[name.strip()] = value.strip().strip('"') or True
    return out


@dataclass
class Response:
    owner: str                       # whose data the body contains (None for a public page)
    headers: dict = field(default_factory=dict)


@dataclass
class Settings:
    key_headers: tuple = ()          # request headers added to the cache key by the CDN configuration
    min_ttl: int = 0                 # a CDN minimum TTL that overrides origin directives when above 0
    heuristic_ttl: int = 0           # freshness given to heuristically cacheable responses without explicit freshness


class SharedCache:
    def __init__(self, settings=Settings()):
        self.s = settings
        self.entries = {}            # key -> list of (stored_at, ttl, request_headers, response)

    def key(self, path, req):
        return (path,) + tuple((h, req.get(h)) for h in self.s.key_headers)

    def storable(self, req, resp):
        d = directives(resp.headers.get('Cache-Control'))
        if self.s.min_ttl > 0:
            return True, 'CDN minimum TTL overrides the origin'
        if 'no-store' in d:
            return False, 'no-store'
        if 'private' in d:
            return False, 'private: a shared cache must not store it'
        if 'Authorization' in req and not ({'must-revalidate', 'public', 's-maxage'} & set(d)):
            return False, 'request had Authorization and no public, s-maxage or must-revalidate'
        if {'public', 'max-age', 's-maxage'} & set(d) or 'Expires' in resp.headers:
            return True, 'explicit freshness or public'
        return True, 'heuristically cacheable status 200'

    def ttl(self, resp):
        d = directives(resp.headers.get('Cache-Control'))
        ttl = int(d['s-maxage']) if 's-maxage' in d else int(d['max-age']) if 'max-age' in d else self.s.heuristic_ttl
        if 'no-cache' in d:
            ttl = 0              # must revalidate before every reuse; modelled as never fresh
        return max(ttl, self.s.min_ttl)

    def lookup(self, path, req, now):
        for stored_at, ttl, sreq, resp in self.entries.get(self.key(path, req), []):
            if now - stored_at >= ttl:
                continue
            vary = [h.strip() for h in resp.headers.get('Vary', '').split(',') if h.strip()]
            if '*' in vary:
                continue
            if all(sreq.get(h) == req.get(h) for h in vary):
                return resp
        return None

    def get(self, path, req, now, origin):
        hit = self.lookup(path, req, now)
        if hit is not None:
            return hit, 'hit', ''
        resp = origin(path, req)
        ok, why = self.storable(req, resp)
        if ok and self.ttl(resp) > 0:
            self.entries.setdefault(self.key(path, req), []).insert(0, (now, self.ttl(resp), dict(req), resp))
        return resp, 'miss', why if not ok else ('stored for %d s' % self.ttl(resp) if self.ttl(resp) > 0 else 'not fresh, not reused')
