"""Offline model of etcd range authorization: the auth check and the store, side by side.

Author: Sandeep Belgavi. Original model; no etcd code is copied. Usage: python range_model.py [--json]
The keyspace is foo, goo, zoo, as in probe_range_end.py. Before 3.5.37, 3.6.18 and 3.7.5 the store read a present
but empty range_end as open-ended while the auth check read it as one key.
"""
import json
import sys

KEYS = ['foo', 'goo', 'zoo']
FIXED = {'3.5.37', '3.6.18', '3.7.5'}
VERSIONS = ['3.5.36', '3.6.17', '3.7.4', '3.5.37', '3.6.18', '3.7.5']
ENDS = {'absent': None, 'empty': b'', 'zero': b'\x00', 'prefix': b'fop'}


def arrives(end, transport, version):
    """What the server sees. Proto3 clients never send an empty bytes field; protobuf-go (3.7) drops it."""
    if end != b'':
        return end
    if transport == 'client' or (transport == 'grpc' and version.startswith('3.7')):
        return None
    return b''


def auth_interval(key, end):
    """The auth layer treats range_end as a range only when it has a length."""
    if not end:
        return (key, None)            # one key
    if end == b'\x00':
        return (key, b'')             # open-ended
    return (key, end)


def store_keys(key, end, fixed):
    """mkGteRange: before the fix an empty non-nil end already meant open-ended to MVCC."""
    if end == b'' and fixed:
        end = None
    if end is None:
        return [k for k in KEYS if k.encode() == key]
    if end in (b'', b'\x00'):
        return [k for k in KEYS if k.encode() >= key]
    return [k for k in KEYS if key <= k.encode() < end]


def grant_covers(grant, interval):
    gkey, gend = grant
    key, end = interval
    if end is None:
        return key == gkey if gend is None else (key >= gkey and (gend == b'' or key < gend))
    if gend is None:
        return False
    if gend == b'':
        return key >= gkey
    return key >= gkey and end != b'' and end <= gend


def request(version, end_name, transport='grpc', grant=(b'foo', None), key=b'foo'):
    end = arrives(ENDS[end_name], transport, version)
    allowed = grant_covers(grant, auth_interval(key, end))
    touched = store_keys(key, end, version in FIXED) if allowed else []
    granted = [k for k in KEYS if grant_covers(grant, (k.encode(), None))]
    return {'permitted': allowed, 'keys': touched, 'beyond_grant': [k for k in touched if k not in granted]}


def table(transport='grpc'):
    return {v: {e: (r['keys'] if r['permitted'] else 'denied') for e in ENDS for r in [request(v, e, transport)]} for v in VERSIONS}


if __name__ == '__main__':
    t = {tr: table(tr) for tr in ('grpc', 'inprocess', 'client')}
    if '--json' in sys.argv:
        print(json.dumps(t, indent=1))
    else:
        for tr, rows in t.items():
            print(tr)
            for v, row in rows.items():
                print(' ', v, ' | '.join(','.join(x) if isinstance(x, list) else x for x in row.values()))
