"""A gateway with two database pools and three startup policies, modelled from LiteLLM pull requests 56427 and 56443.

Author: Sandeep Belgavi. Original model; it does not run LiteLLM and its numbers are arithmetic on documented
defaults, not measurements. Usage: python gateway_model.py [--json]
Pools: 'orm' (the original ORM connection, used for master-key administration) and 'native' (the pool that serves
virtual-key lookups). Pool states: ok, refused, blackhole (drops packets), tls_mismatch.
"""
import json
import sys

STATES = ('ok', 'refused', 'blackhole', 'tls_mismatch')
POLICIES = ('check_one', 'check_all', 'check_all_allow_degraded')


def dial_wait(state, connect_timeout_s, pool_timeout_s):
    """Seconds a dial takes before it succeeds or fails. connect_timeout_s None means ignored (the old native pool)."""
    if state != 'blackhole':
        return 0
    if connect_timeout_s is None or connect_timeout_s == 0:
        return pool_timeout_s
    return min(connect_timeout_s, pool_timeout_s)


def boot(policy, pools, connect_timeout_s, pool_timeout_s):
    if policy not in POLICIES or any(s not in STATES for s in pools.values()):
        raise ValueError('unknown policy or pool state')
    waits = {n: dial_wait(state, connect_timeout_s, pool_timeout_s) for n, state in pools.items()}
    failed = [n for n, s in pools.items() if s != 'ok']
    if policy == 'check_one':
        up = pools['orm'] == 'ok'
    elif policy == 'check_all':
        up = not failed
    else:  # check_all_allow_degraded
        up = not any(pools[n] == 'tls_mismatch' for n in failed)
    return {'starts': up, 'boot_wait_s': max(waits.values()), 'failed_pools': failed,
            'readiness': 'ready' if up else 'not ready', 'pools': dict(pools),
            'connect_timeout_s': connect_timeout_s, 'pool_timeout_s': pool_timeout_s}


def route(gw, key_kind):
    """Status and wait for one request after boot. master keys use the ORM pool, virtual keys the native pool."""
    if not gw['starts']:
        return {'status': None, 'wait_s': 0, 'note': 'none served'}
    pool = 'orm' if key_kind == 'master' else 'native'
    state = gw['pools'][pool]
    if state == 'ok':
        return {'status': 200, 'wait_s': 0, 'note': 'ok'}
    wait = dial_wait(state, gw['connect_timeout_s'], gw['pool_timeout_s'])
    return {'status': 503, 'wait_s': wait, 'note': 'no_db_connection'}


def tables():
    tls = {'orm': 'ok', 'native': 'tls_mismatch'}
    t1 = []
    for policy in POLICIES:
        gw = boot(policy, tls, 5, 60)
        t1.append({'policy': policy, 'starts': gw['starts'], 'readiness': gw['readiness'],
                   'master': route(gw, 'master'), 'virtual': route(gw, 'virtual')})
    hole = {'orm': 'ok', 'native': 'blackhole'}
    t2 = []
    for label, policy, connect in (('ignored (old)', 'check_one', None), ('5 s (new default)', 'check_all', 5), ('0 (opt out)', 'check_all', 0)):
        gw = boot(policy, hole, connect, 60)
        t2.append({'connect_timeout': label, 'pool_timeout_s': 60, 'starts': gw['starts'], 'boot_wait_s': gw['boot_wait_s'],
                   'first_virtual_key_request': route(gw, 'virtual')})
    return {'tls_mismatch_on_native_pool': t1, 'blackholed_native_pool': t2}


if __name__ == '__main__':
    t = tables()
    if '--json' in sys.argv:
        print(json.dumps(t, indent=1))
    else:
        for r in t['tls_mismatch_on_native_pool']:
            print(f"{r['policy']:26} starts={r['starts']!s:5} {r['readiness']:9} master={r['master']['status'] or r['master']['note']} virtual={r['virtual']['status'] or r['virtual']['note']}")
        for r in t['blackholed_native_pool']:
            v = r['first_virtual_key_request']
            print(f"connect {r['connect_timeout']:18} boot wait {r['boot_wait_s']:>2} s, starts={r['starts']!s:5} first virtual-key request: {('waits %d s, %s' % (v['wait_s'], v['status'])) if v['status'] else 'refused at boot'}")
