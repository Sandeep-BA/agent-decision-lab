"""Run the bounded pager against six synthetic catalog shapes. Author: Sandeep Belgavi."""
import json
import bounded as B

SHAPES = {
    'endless cursor, 10 per page': B.fake_server('endless'),
    '1 page of 1,000': B.fake_server('finite', 1000, 1),
    '1 page of 1,001': B.fake_server('finite', 1001, 1),
    'exactly 100 pages of 1': B.fake_server('finite', 1, 100),
    'cursor cycles 1,2,0,1': B.fake_server('loop'),
    'one 2 MB page': B.fake_server('huge', 1, 1, 2_000_000),
}

if __name__ == '__main__':
    out = {}
    for name, fetch in SHAPES.items():
        try:
            out[name] = {'result': 'loaded', 'items': len(B.list_all(fetch))}
        except B.DiscoveryLimit as e:
            out[name] = {'result': 'refused', 'limit': e.kind, 'pages': e.pages, 'items': e.items, 'message': str(e)}
    print(json.dumps(out, indent=2))
