"""List, watch, 410 Gone and bookmarks in a small deterministic model. Author: Sandeep Belgavi.

This models the documented contract of the Kubernetes API. It is not client-go and it talks to no cluster.
"""


class Gone(Exception):
    """HTTP 410: the requested resourceVersion is older than the retained history."""


class Server:
    def __init__(self, keep):
        self.rv, self.keep, self.objects, self.events = 100, keep, {}, []

    def _emit(self, kind, name, labels):
        self.rv += 1
        self.events.append((self.rv, kind, name, dict(labels)))
        self.events = self.events[-self.keep:]

    def put(self, name, **labels):
        kind = 'MODIFIED' if name in self.objects else 'ADDED'
        self.objects[name] = labels
        self._emit(kind, name, labels)

    def delete(self, name):
        self._emit('DELETED', name, self.objects.pop(name))

    def list(self, team=None):
        return self.rv, {n: dict(l) for n, l in self.objects.items() if team in (None, l.get('team'))}

    def watch(self, since, team=None, bookmark=False):
        oldest = self.events[0][0] if self.events else self.rv + 1
        if since < oldest - 1:
            raise Gone(f'resourceVersion {since} is too old, oldest retained is {oldest}')
        out = [e for e in self.events if e[0] > since and team in (None, e[3].get('team'))]
        if bookmark:
            out.append((self.rv, 'BOOKMARK', None, {}))
        return out


class Client:
    """mode 'merge' upserts the new list into the old cache; 'replace' diffs against it."""

    def __init__(self, server, mode='replace', team=None, bookmarks=False):
        self.s, self.mode, self.team, self.bookmarks = server, mode, team, bookmarks
        self.cache, self.rv, self.handled, self.relists = {}, None, [], 0

    def handle(self, kind, name):
        self.handled.append((kind, name))

    def relist(self):
        self.relists += 1
        rv, fresh = self.s.list(self.team)
        if self.mode == 'replace':
            for name in [n for n in self.cache if n not in fresh]:
                self.cache.pop(name)
                self.handle('DELETED (from diff)', name)
        for name, labels in fresh.items():
            if self.cache.get(name) != labels:
                self.handle('ADDED' if name not in self.cache else 'MODIFIED', name)
                self.cache[name] = labels
        self.rv = rv

    def sync(self):
        """One connection: deliver everything available, or relist when the version is too old."""
        if self.rv is None:
            return self.relist()
        try:
            events = self.s.watch(self.rv, self.team, self.bookmarks)
        except Gone:
            return self.relist()
        for rv, kind, name, labels in events:
            self.rv = rv
            if kind == 'BOOKMARK':
                continue
            if kind == 'DELETED':
                self.cache.pop(name, None)
            else:
                self.cache[name] = labels
            self.handle(kind, name)

    def ghosts(self):
        return sorted(set(self.cache) - set(self.s.list(self.team)[1]))


def missed_delete(mode, outage_events, keep=5):
    """The client disconnects, one object is deleted, then other objects change."""
    s = Server(keep)
    for n in ('worker-a', 'worker-b', 'worker-c'):
        s.put(n, team='desk')
    c = Client(s, mode)
    c.sync()
    s.delete('worker-b')
    for i in range(outage_events - 1):
        s.put('worker-c', team='desk', build=str(i))
    c.sync()
    return c


def quiet_selector(bookmarks, rounds=6, per_round=4, keep=5):
    """A client that watches a quiet team reconnects every round while another team is busy."""
    s = Server(keep)
    s.put('quiet-1', team='returns')
    c = Client(s, team='returns', bookmarks=bookmarks)
    c.sync()
    for r in range(rounds):
        for i in range(per_round):
            s.put(f'busy-{i}', team='desk', build=str(r))
        c.sync()
    return c


def main():
    print('history keeps 5 events')
    for mode in ('merge', 'replace'):
        for n in (3, 5, 6, 12):
            c = missed_delete(mode, n)
            path = 'relist after 410' if c.relists == 2 else 'watch resumed'
            print(f'{mode:8} events during outage={n:<3} {path:17} ghosts={c.ghosts()} deletes handled={[k for k, _ in c.handled if k.startswith("DEL")]}')
    for b in (False, True):
        c = quiet_selector(b)
        print(f'quiet selector, bookmarks={b!s:5} reconnects=6 relists={c.relists - 1}')


if __name__ == '__main__':
    main()
