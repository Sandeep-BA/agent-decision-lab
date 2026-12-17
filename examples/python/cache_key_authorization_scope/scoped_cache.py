"""Exact response cache keyed by request and caller scope. Author: Sandeep Belgavi.

The rule: a cached answer may be shared only between callers whose authorisation scope is the same. The
partition is derived from the authenticated caller, never from request headers or body fields, and appended
after any caller-chosen key so a request cannot move itself into another partition. Synthetic data only;
no gateway or model is called.
"""
import argparse, hashlib, json


def partition(caller, scope='key'):
    if scope not in ('key', 'team'):
        raise ValueError('scope must be key or team')
    if scope == 'team' and caller.get('team'):
        fields = ['team', caller['team']]
    elif caller.get('key') or caller.get('user') or caller.get('email'):
        fields = ['key', caller.get('org'), caller.get('team'), caller.get('key'), caller.get('user'), caller.get('email')]
    else:
        return None  # unknown caller: do not cache
    return hashlib.sha256(json.dumps(fields).encode()).hexdigest()[:16]


def cache_key(request, caller, scope='key'):
    part = partition(caller, scope)
    if part is None:
        return None
    if 'cache_key' in request:
        base = str(request['cache_key'])
    else:
        body = json.dumps({k: v for k, v in request.items() if k != 'cache_key'}, sort_keys=True, separators=(',', ':'))
        base = hashlib.sha256(body.encode()).hexdigest()
    return base if base.endswith(':' + part) else base + ':' + part


class Cache:
    def __init__(self, scope='key', partitioned=True):
        self.scope, self.partitioned, self.store, self.log = scope, partitioned, {}, []

    def _key(self, request, caller):
        if self.partitioned:
            return cache_key(request, caller, self.scope)
        body = json.dumps(request, sort_keys=True, separators=(',', ':'))
        return request.get('cache_key') or hashlib.sha256(body.encode()).hexdigest()

    def get_or_call(self, request, caller, backend):
        key = self._key(request, caller)
        if key is not None and key in self.store:
            self.log.append(('hit', caller.get('user')))
            return self.store[key]
        answer = backend(request, caller)
        if key is not None:
            self.store[key] = answer
        self.log.append(('miss' if key is not None else 'bypass', caller.get('user')))
        return answer


CASES = {'geetha': ['CASE-4101', 'CASE-4107'], 'jenya': ['CASE-4112', 'CASE-4120']}


def help_desk_backend(request, caller):
    """Stands in for retrieval plus a model call: the answer depends on who asks."""
    return 'Open cases: ' + ', '.join(CASES.get(caller.get('user'), []))


def demo(partitioned):
    cache = Cache(partitioned=partitioned)
    req = {'model': 'help-desk', 'messages': [{'role': 'user', 'content': 'List the open cases assigned to me'}]}
    geetha = {'key': 'key-id-geetha', 'user': 'geetha', 'team': 'returns'}
    jenya = {'key': 'key-id-jenya', 'user': 'jenya', 'team': 'returns'}
    return {'geetha': cache.get_or_call(req, geetha, help_desk_backend), 'jenya': cache.get_or_call(req, jenya, help_desk_backend), 'log': cache.log}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    out = {'unpartitioned': demo(False), 'partitioned': demo(True)}
    if a.json:
        print(json.dumps(out, indent=1))
        return
    for mode, r in out.items():
        print(f"{mode:14} geetha -> {r['geetha']} | jenya -> {r['jenya']} | {r['log']}")


if __name__ == '__main__':
    main()
