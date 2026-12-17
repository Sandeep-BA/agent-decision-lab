"""A bucketed map whose composite keys hash by sum, with a buggy and a fixed overwrite.

Author: Sandeep Belgavi. This is a teaching model, not OPA's code. It shows why
an order-insensitive hash plus an overwrite that drops the rest of the collision
chain loses every key stored after the replaced one in the same bucket. That
matches what the 1.23.2 binary did: decoy, key, decoy lost the key, key, decoy,
key lost the decoy, and key, decoy, decoy lost nothing.
"""
import itertools

KEY = ('db', 'delete')
DECOY = ('delete', 'db')


def element_hash(s):
    h = 0
    for ch in s:
        h = (h * 31 + ord(ch)) % 1_000_003
    return h


def sum_hash(key):
    """Order-insensitive: every permutation of the elements collides."""
    return sum(element_hash(e) for e in key)


class BucketMap:
    def __init__(self, fixed):
        self.fixed = fixed
        self.buckets = {}
        self.size = 0

    def put(self, key, value=True):
        bucket = self.buckets.setdefault(sum_hash(key), [])
        for i, (k, _) in enumerate(bucket):
            if k == key:
                if self.fixed:
                    bucket[i] = (key, value)  # replace in place, keep neighbours
                else:
                    # the replacement entry loses the link to the rest of the chain
                    self.buckets[sum_hash(key)] = bucket[:i] + [(key, value)]
                return
        bucket.append((key, value))
        self.size += 1  # the size counter is not touched by the overwrite

    def get(self, key):
        for k, v in self.buckets.get(sum_hash(key), []):
            if k == key:
                return v
        return None

    def keys_by_lookup(self, candidates):
        return [k for k in candidates if self.get(k) is not None]


def sequences(max_len=3):
    """Every order of KEY and DECOY of length 1..max_len: 2 + 4 + 8 = 14."""
    for n in range(1, max_len + 1):
        yield from itertools.product((KEY, DECOY), repeat=n)


def lost_keys(seq, fixed):
    m = BucketMap(fixed)
    for k in seq:
        m.put(k)
    return [k for k in dict.fromkeys(seq) if m.get(k) is None], m


def label(seq):
    return ', '.join('key' if k == KEY else 'decoy' for k in seq)


def report():
    rows = []
    for seq in sequences():
        buggy, bm = lost_keys(seq, fixed=False)
        fixed, _ = lost_keys(seq, fixed=True)
        rows.append({'order': label(seq), 'buggy_lost': [label([k]) for k in buggy],
                     'buggy_size': bm.size, 'fixed_lost': [label([k]) for k in fixed]})
    return rows


if __name__ == '__main__':
    assert sum_hash(KEY) == sum_hash(DECOY)
    rows = report()
    print(f'{len(rows)} sequences checked')
    for r in rows:
        if r['buggy_lost'] or r['fixed_lost']:
            print(f"{r['order']:<20} buggy lost {r['buggy_lost']} (size still {r['buggy_size']}), "
                  f"fixed lost {r['fixed_lost']}")
    print('fixed model lost keys in', sum(1 for r in rows if r['fixed_lost']), 'sequences')
