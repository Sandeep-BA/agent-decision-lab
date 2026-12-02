"""Compare four placements of 1,000 agent tenants on 16 workers. Author: Sandeep Belgavi."""
import json

from cells import blast, exact

TENANTS = [f'T-{i:04d}' for i in range(1, 1001)]
POISON = ['T-0042']            # one tenant whose prompts wedge every worker they reach
TWO_POISON = ['T-0042', 'T-0777']

CONFIGS = {
    'shared_pool': dict(cells=1, workers_per_cell=16, shard_size=16),
    'four_cells': dict(cells=4, workers_per_cell=4, shard_size=4),
    'shuffle_shard_k2': dict(cells=1, workers_per_cell=16, shard_size=2),
    'cells_plus_shuffle_k2': dict(cells=2, workers_per_cell=8, shard_size=2),
}


def main():
    out = {}
    for name, c in CONFIGS.items():
        e = exact(c['workers_per_cell'], c['shard_size'], c['cells'])
        out[name] = {
            'config': c,
            'exact': {k: round(v, 4) if isinstance(v, float) else v for k, v in e.items()},
            'one_poison_tenant': blast(TENANTS, poison=POISON, **c),
            'two_poison_tenants': blast(TENANTS, poison=TWO_POISON, **c),
        }
    return out


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
