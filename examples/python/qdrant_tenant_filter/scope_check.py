"""Check a Qdrant filter for a tenant scope before sending it. Author: Sandeep Belgavi.

Encodes the rule that Qdrant 1.21 enforces with strict_mode_config.require_tenant_filter (pull
request 11389): a filtered read must have a `match` condition (`value` or `any`) on a tenant key in
the top-level `must`. `should`, `must_not`, nested filters and prefetch filters do not count.
The check adds what the server does not: the matched tenant must be the caller's own.
Standard library only.
"""


def tenant_values(flt, tenant_keys):
    """Values the top-level must pins the tenant key to, or None when there is no such condition."""
    for cond in (flt or {}).get('must') or []:
        if isinstance(cond, dict) and cond.get('key') in tenant_keys and isinstance(cond.get('match'), dict):
            m = cond['match']
            if 'value' in m:
                return [m['value']]
            if 'any' in m:
                return list(m['any'])
    return None


def server_accepts(flt, tenant_keys):
    """What Qdrant 1.21 decides for a checked read (search, query, scroll, count, facet and others)."""
    return tenant_values(flt, tenant_keys) is not None


def caller_scoped(flt, tenant_keys, caller_tenant):
    """Stricter: exactly the caller's tenant and nothing else."""
    return tenant_values(flt, tenant_keys) == [caller_tenant]


if __name__ == '__main__':
    keys = {'store_id'}
    t = {'key': 'store_id', 'match': {'value': 'store-geetha'}}
    for name, f in [('no filter', None), ('must value', {'must': [t]}), ('should only', {'should': [t]}),
                    ('must any of two', {'must': [{'key': 'store_id', 'match': {'any': ['store-geetha', 'store-jenya']}}]})]:
        print(f'{name:16} server accepts={server_accepts(f, keys)!s:5} caller scoped={caller_scoped(f, keys, "store-geetha")}')
