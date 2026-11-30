"""Bound what an MCP server can make a client discover. Author: Sandeep Belgavi.

`list_all` walks a paginated list method (tools/list, prompts/list, resources/list) through a caller-supplied
`fetch(cursor)` and enforces five ceilings that a malicious or broken server could otherwise exceed:
pages, items, encoded bytes per page, total wall-clock time, and a cursor the server has already returned.
Standard library only. The fetch function is injected so the policy can be tested without a server.
"""
import json
import time


class DiscoveryLimit(Exception):
    def __init__(self, kind, message, pages, items):
        super().__init__(message)
        self.kind, self.pages, self.items = kind, pages, items


def list_all(fetch, max_pages=100, max_items=1000, max_page_bytes=1_048_576, max_seconds=30.0, clock=time.monotonic):
    started, cursor, seen, pages, items = clock(), None, set(), 0, []
    while True:
        if max_pages is not None and pages >= max_pages:
            raise DiscoveryLimit('pages', f'continuation cursor after page {pages}; limit is {max_pages}', pages, len(items))
        raw = fetch(cursor)
        pages += 1
        if max_page_bytes is not None and len(raw) > max_page_bytes:
            raise DiscoveryLimit('page_bytes', f'page {pages} is {len(raw)} bytes; limit is {max_page_bytes}', pages, len(items))
        page = json.loads(raw)
        items.extend(page.get('tools', []))
        if max_items is not None and len(items) > max_items:
            raise DiscoveryLimit('items', f'{len(items)} items after page {pages}; limit is {max_items}', pages, len(items))
        if max_seconds is not None and clock() - started > max_seconds:
            raise DiscoveryLimit('time', f'discovery took longer than {max_seconds} s', pages, len(items))
        cursor = page.get('nextCursor')
        if cursor is None:
            return items
        if cursor in seen:
            raise DiscoveryLimit('cursor_repeat', f'cursor {cursor!r} was already returned; the server is looping', pages, len(items))
        seen.add(cursor)


def fake_server(shape, per_page=10, pages=None, page_bytes=None):
    """Return fetch(cursor) for a synthetic catalog: 'finite', 'endless', 'loop' (cursor cycles) or 'huge' (padding)."""
    def fetch(cursor):
        n = int(cursor) if cursor else 0
        tools = [{'name': f'lookup_{n}_{i}', 'description': 'Synthetic catalog entry.', 'inputSchema': {'type': 'object'}} for i in range(per_page)]
        if shape == 'huge':
            tools[0]['description'] = 'x' * page_bytes
        if shape == 'loop':
            nxt = str((n + 1) % 3)
        elif shape == 'endless' or (shape in ('finite', 'huge') and n + 1 < pages):
            nxt = str(n + 1)
        else:
            nxt = None
        body = {'tools': tools}
        if nxt is not None:
            body['nextCursor'] = nxt
        return json.dumps(body)
    return fetch
