r"""Why cleaning "/query?" + raw_query as a path is an open redirect, and the fix.

Author: Sandeep Belgavi. Original teaching code. `go_path_clean` ports the documented rules of
Go's path.Clean (lexical, slash-separated): collapse repeated slashes, drop "." segments, let ".."
remove the segment before it, and never climb above the root of a rooted path.

    python redirect_join.py      # table of Location values and browser-resolved targets, JSON
"""
import json
import posixpath
from urllib.parse import urljoin, urlsplit

QUERIES = ['g0.expr=up', '/../\\evil.example', '/..//evil.example', 'g0.expr=a/../b', '/../../x']
PREFIXES = ['', '/prom']


def go_path_clean(p):
    if p == '':
        return '.'
    rooted = p.startswith('/')
    out = []
    for seg in p.split('/'):
        if seg in ('', '.'):
            continue
        if seg == '..':
            if out and out[-1] != '..':
                out.pop()
            elif not rooted:
                out.append('..')
            continue
        out.append(seg)
    cleaned = '/'.join(out)
    if rooted:
        return '/' + cleaned
    return cleaned or '.'


def vulnerable_location(prefix, raw_query):
    """3.16.0 behaviour: the whole string, query included, goes through path.Join / path.Clean."""
    return go_path_clean(prefix + '/query?' + raw_query)


def fixed_location(prefix, raw_query):
    """3.17.0 behaviour: clean only the path, then append the raw query unchanged."""
    target = urlsplit(prefix + '/query')
    loc = go_path_clean(target.path)
    return loc + '?' + raw_query if raw_query else loc


def browser_target(request_url, location):
    """Resolve a Location the way a browser does for http(s): a backslash counts as a slash."""
    if urlsplit(request_url).scheme in ('http', 'https'):
        location = location.replace('\\', '/')
    return urljoin(request_url, location)


def is_safe(request_url, location, prefix):
    """Same scheme, host and port as the request, and still under the route prefix."""
    req, dest = urlsplit(request_url), urlsplit(browser_target(request_url, location))
    return (dest.scheme, dest.netloc) == (req.scheme, req.netloc) and dest.path.startswith(prefix + '/')


def table(base='http://127.0.0.1:9090'):
    rows = []
    for prefix in PREFIXES:
        for q in QUERIES:
            req = f'{base}{prefix}/graph?{q}'
            v, f = vulnerable_location(prefix, q), fixed_location(prefix, q)
            rows.append({'prefix': prefix, 'query': q, 'vulnerable': v, 'fixed': f,
                         'vulnerable_resolves_to': browser_target(req, v), 'vulnerable_safe': is_safe(req, v, prefix),
                         'fixed_safe': is_safe(req, f, prefix)})
    return rows


def main():
    out = {'rows': table(),
           'posixpath_normpath_keeps_leading_double_slash': posixpath.normpath('//evil.example'),
           'go_path_clean_of_same': go_path_clean('//evil.example')}
    print(json.dumps(out, indent=2))
    return out


if __name__ == '__main__':
    main()
