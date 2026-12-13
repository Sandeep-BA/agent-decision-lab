"""A one-shard model of a deny-list (not-equal) filter built from a doc ID universe.

Author: Sandeep Belgavi. Original teaching code; not Weaviate code. An insert takes its doc ID
(which enters the universe) before it writes its row. A not-equal search walks universe minus the
posting list and drops IDs it finds no row for. With policy "prune_all" it drops any such ID, which
can remove an insert still in flight. With policy "watermark" it drops only IDs below the doc ID
count recorded when the universe was built (at load), so later IDs are kept and looked up.

    python shard.py      # the scenario table as JSON
"""
import json


class Shard:
    def __init__(self, policy, cases=1000):
        assert policy in ('prune_all', 'watermark')
        self.policy = policy
        self.counter = 0
        self.rows = {}            # doc_id -> {field: value}
        self.index = {}           # (field, value) -> set of doc_ids
        self.universe = set()
        self.extra_lookups = 0    # lookups of IDs that had no row, summed over searches
        for i in range(cases):
            self.insert({'status': 'closed' if i % 2 else 'open', 'case': f'CASE-{4000 + i}'})
        self.reload()

    # --- writes ---------------------------------------------------------------
    def begin_insert(self):
        doc_id = self.counter
        self.counter += 1
        self.universe.add(doc_id)          # the ID is visible to the universe before the row exists
        return doc_id

    def finish_insert(self, doc_id, row):
        self.rows[doc_id] = row
        for field, value in row.items():
            self.index.setdefault((field, value), set()).add(doc_id)

    def insert(self, row):
        doc_id = self.begin_insert()
        self.finish_insert(doc_id, row)
        return doc_id

    # --- load -----------------------------------------------------------------
    def reload(self):
        """Rebuild the universe from the rows that exist, and record the watermark."""
        self.universe = set(self.rows)
        self.watermark = self.counter

    # --- reads ----------------------------------------------------------------
    def equal(self, field, value):
        return sorted(self.index.get((field, value), set()))

    def not_equal(self, field, value):
        hits = self.index.get((field, value), set())
        result = []
        for doc_id in sorted(self.universe - hits):
            if doc_id in self.rows:
                result.append(doc_id)
            elif self.policy == 'prune_all' or doc_id < self.watermark:
                self.universe.discard(doc_id)   # the dead-ID cleanup
            else:
                self.extra_lookups += 1         # kept: may belong to an insert in flight
        return result


def scenario(policy, search_inside_window=True, later_searches=3):
    s = Shard(policy)
    new = {'status': 'open', 'case': 'CASE-5120'}
    doc_id = s.begin_insert()
    if search_inside_window:
        s.not_equal('status', 'closed')
    s.finish_insert(doc_id, new)
    found = [doc_id in s.not_equal('status', 'closed') for _ in range(later_searches)]
    in_equal = doc_id in s.equal('status', 'open')
    s.reload()
    after_reload = doc_id in s.not_equal('status', 'closed')
    return {'policy': policy, 'search_inside_window': search_inside_window, 'doc_id': doc_id,
            'later_searches_found': found, 'found_by_equal_filter': in_equal, 'found_after_reload': after_reload}


def failed_write(searches=3):
    """Under the watermark: an insert that takes an ID and never writes its row."""
    s = Shard('watermark')
    before = s.extra_lookups
    s.begin_insert()                       # the write fails here; the row never appears
    counts = []
    for _ in range(searches):
        n = len(s.not_equal('status', 'closed'))
        counts.append(n)
    return {'open_results_per_search': counts, 'extra_lookups': s.extra_lookups - before,
            'expected_open': len(s.equal('status', 'open'))}


def main():
    out = {'scenarios': [scenario(p, w) for p in ('prune_all', 'watermark') for w in (True, False)],
           'failed_write_under_watermark': failed_write()}
    print(json.dumps(out, indent=2))
    return out


if __name__ == '__main__':
    main()
