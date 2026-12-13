"""Model of Prometheus 3.17 remote-write shard assignment: by series reference versus shard_by_labels.

Author: Sandeep Belgavi. Original teaching model written from the rules described in
prometheus/prometheus pull request 20687; it is not Prometheus code. A stable BLAKE2 hash
stands in for Labels.HashForLabels, so shard numbers differ from a real Prometheus, but the
assignment rules are the same: a group starts at its hash, fills buckets of max_samples_per_send
series, rolls over to bucket+1, and the shard is bucket % number_of_shards.
"""
import hashlib
import json
import statistics
import sys

SHARDS = 16
MAX_SAMPLES_PER_SEND = 2000


def label_hash(labels, names):
    """Hash of the configured label values; None when the series has none of them (fallback)."""
    present = [(n, labels[n]) for n in sorted(names) if n in labels]
    if not present:
        return None
    raw = ';'.join(f'{n}={v}' for n, v in present).encode()
    return int.from_bytes(hashlib.blake2b(raw, digest_size=8).digest(), 'big')


class ShardByLabels:
    def __init__(self, names, bucket_size=MAX_SAMPLES_PER_SEND):
        self.names, self.bucket_size, self.groups = names, bucket_size, {}

    def key(self, ref, labels):
        h = label_hash(labels, self.names)
        if h is None:
            return ref                      # series matching none of the labels: shard by reference
        g = self.groups.get(h)
        if g is None:
            g = self.groups[h] = {'bucket': h, 'count': 0, 'active': 0}
        elif g['count'] >= self.bucket_size:
            g['bucket'] += 1                # stripe a large group onto the next shard
            g['count'] = 0
        g['count'] += 1
        g['active'] += 1
        return g['bucket']


def fixture():
    """Synthetic help-desk platform: 38 targets x 300 series, one 5,000-series and one 12,000-series target."""
    targets = [(f'helpdesk-{i:02d}', 300) for i in range(38)] + [('search', 5000), ('federate', 12000)]
    ref, series = 0, []
    for name, n in targets:
        for i in range(n):
            ref += 1
            series.append((ref, {'job': name, 'instance': f'{name}:9100', '__name__': f'm{i}'}))
    return series


def assign(series, by_labels, shards=SHARDS, bucket_size=MAX_SAMPLES_PER_SEND):
    model = ShardByLabels(['job', 'instance'], bucket_size) if by_labels else None
    out = []
    for ref, labels in series:
        key = model.key(ref, labels) if model else ref
        out.append((key % shards, labels['instance']))
    return out


def summary(assigned, shards=SHARDS):
    per_shard = [0] * shards
    targets = [set() for _ in range(shards)]
    for shard, inst in assigned:
        per_shard[shard] += 1
        targets[shard].add(inst)
    fed = {s for s, inst in assigned if inst == 'federate:9100'}
    return {'series_per_shard_min': min(per_shard), 'series_per_shard_max': max(per_shard),
            'targets_per_shard_median': statistics.median(len(t) for t in targets),
            'shards_with_federate_series': len(fed)}


def main():
    series = fixture()
    result = {'series': len(series), 'shards': SHARDS, 'max_samples_per_send': MAX_SAMPLES_PER_SEND,
              'by_reference': summary(assign(series, False)), 'shard_by_labels': summary(assign(series, True))}
    json.dump(result, sys.stdout, indent=2)
    print()
    return result


if __name__ == '__main__':
    main()
