"""Author: Sandeep Belgavi. Model of Traefik's TLS-options conflict detection before and after the
trailing-dot fix (GHSA-9657-c2gv-wjpj, Traefik v2.11.64 / v3.7.20 / v3.8.0, released 2026-11-23).

Written from findConflictingRouters and resolveHTTPTLSOptions in pkg/server/aggregator.go at v3.7.20 and
the diff of PR 14192. This is a teaching model, not Traefik code: one entry point per router line,
Host rules only, and resolved option names without provider qualification.

Router line format:  <name> <entryPoint> <host[,host...]|-> <tls-option>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

PATCHED = ('2.11.64', '3.7.20', '3.8.0')
VULNERABLE = ('2.11.63', '3.7.19')


def parse(text: str) -> list[dict]:
    routers, names = [], set()
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        parts = line.split()
        if len(parts) != 4:
            raise ValueError(f'line {n}: expected "<name> <entryPoint> <hosts|-> <tls-option>"')
        name, ep, hosts, option = parts
        if name in names:
            raise ValueError(f'line {n}: router {name} defined twice')
        names.add(name)
        # ParseDomains lower-cases the domains of Host and HostSNI rules.
        domains = [] if hosts == '-' else [h.lower() for h in hosts.split(',') if h]
        routers.append({'name': name, 'entryPoint': ep, 'domains': domains, 'option': option})
    if not routers:
        raise ValueError('enter at least one router')
    return routers


def resolve(routers: list[dict], version: str, strict: bool) -> dict:
    if version not in PATCHED + VULNERABLE:
        raise ValueError('version must be one of ' + ', '.join(VULNERABLE + PATCHED))
    patched = version in PATCHED
    trace = [f'Setup: Traefik {version} ({"patched" if patched else "before the fix"}), strictTLSOptions {"on" if strict else "off"}, {len(routers)} routers.']
    conflicting: set[str] = set()
    by_ep: dict[str, list[dict]] = {}
    for r in routers:
        by_ep.setdefault(r['entryPoint'], []).append(r)
    for ep, ep_routers in sorted(by_ep.items()):
        groups: dict[str, dict[str, list[str]]] = {}
        for r in ep_routers:
            if not r['domains'] and r['option'] != 'default':
                conflicting.add(r['name'])
                trace.append(f'{ep}: {r["name"]} has no host in its rule but options {r["option"]}; conflict.')
                continue
            for d in r['domains']:
                key = d.removesuffix('.') if patched else d
                groups.setdefault(key, {}).setdefault(r['option'], []).append(r['name'])
        for host, by_option in sorted(groups.items()):
            if len(by_option) > 1:
                names = sorted(n for ns in by_option.values() for n in ns)
                conflicting.update(names)
                trace.append(f'{ep}: host {host} has options {sorted(by_option)} from {names}; conflict detected.')
            else:
                trace.append(f'{ep}: host {host} grouped alone with options {next(iter(by_option))}.')
    rows = []
    for r in routers:
        if r['name'] in conflicting:
            effective = 'disabled' if strict else 'default'
        else:
            effective = r['option']
        rows.append({'router': r['name'], 'entryPoint': r['entryPoint'], 'hosts': ','.join(r['domains']) or '-',
                     'configured': r['option'], 'effective': effective,
                     'conflict': 'yes' if r['name'] in conflicting else 'no'})
    # What clients see: hosts as the Host matcher compares them (case and trailing dot ignored).
    served: dict[tuple, set] = {}
    for r, row in zip(routers, rows):
        if row['effective'] == 'disabled':
            continue
        for d in r['domains']:
            served.setdefault((r['entryPoint'], d.removesuffix('.')), set()).add(row['effective'])
    mixed = sorted(f'{ep}/{h}' for (ep, h), opts in served.items() if len(opts) > 1)
    downgraded = sorted(row['router'] for row in rows if row['configured'] != 'default' and row['effective'] == 'default')
    disabled = sorted(row['router'] for row in rows if row['effective'] == 'disabled')
    for m in mixed:
        trace.append(f'Exposure: {m} is served by routers with different TLS options and no conflict was detected, the condition GHSA-9657-c2gv-wjpj describes.')
    for d in downgraded:
        trace.append(f'Downgrade: {d} asked for its own options but runs with the default options after the conflict.')
    trace.append(f'Outcome: {len(conflicting)} routers in conflict, {len(mixed)} hosts with mixed options, '
                 f'{len(downgraded)} downgraded, {len(disabled)} disabled.')
    return {'metrics': {'conflictsDetected': len(conflicting), 'hostsWithMixedOptions': len(mixed),
                        'protectedDowngraded': len(downgraded), 'routersDisabled': len(disabled)},
            'rows': rows, 'trace': trace}


def audit(routers: list[dict], owners: dict[str, str] | None = None) -> list[str]:
    """Flag hosts written with a trailing dot, and routers claiming a host another owner holds."""
    out = [f'{r["name"]}: host {d} ends with a dot' for r in routers for d in r['domains'] if d.endswith('.')]
    for r in routers:
        for d in r['domains']:
            owner = (owners or {}).get(d.removesuffix('.'))
            if owner and owner != r['name'].split('-')[0]:
                out.append(f'{r["name"]}: host {d.removesuffix(".")} belongs to {owner}')
    return out


def main(argv: list[str]) -> int:
    fixtures = json.loads(Path(__file__).with_name('fixtures.json').read_text(encoding='utf-8'))
    report = {}
    for name, f in fixtures.items():
        r = resolve(parse(f['routers']), f['version'], f['strict'])
        report[name] = r['metrics']
        print(name, json.dumps(r['metrics']))
    if '--write-expected' in argv:
        Path(__file__).with_name('expected.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
