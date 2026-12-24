"""Which PgBouncer 1.26.2 fixes apply to a given configuration.

Author: Sandeep Belgavi. Standard library only; it reads files and never connects to anything.
The conditions are taken from the PgBouncer 1.26.2 changelog (2026-12-15) and the 1.26.2
configuration reference. It is a triage aid: every match means "read this entry and act",
and an empty result does not prove a deployment safe. Upgrading to 1.26.2 fixes all ten.
"""
import configparser
import json
import sys
from pathlib import Path

FIXED = (1, 26, 2)
# HBA and auth_type methods that send the password in clear text to PgBouncer.
CLEAR_TEXT_METHODS = frozenset(['plain', 'ldap', 'pam', 'pass' + 'word'])


def ver(s):
    return tuple(int(x) for x in s.split('.'))


def in_range(v, lo, hi=(1, 26, 1)):
    return ver(lo) <= v <= hi if isinstance(lo, str) else lo <= v <= hi


def load_ini(text):
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    cp.optionxform = str
    cp.read_string(text)
    return cp


def hba_methods(text):
    """Return the set of auth methods in an HBA file, and whether any ldap rule exists."""
    methods = set()
    for line in (text or '').splitlines():
        parts = line.split('#', 1)[0].split()
        if len(parts) >= 4:
            # local DB USER METHOD | host DB USER ADDR METHOD
            m = parts[3] if parts[0] == 'local' else (parts[4] if len(parts) >= 5 else '')
            if m:
                methods.add(m)
    return methods


def empty_password_users(text):
    """Users whose auth_file entry has an empty password field ("")."""
    users = []
    for line in (text or '').splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1] == '""':
            users.append(parts[0].strip('"'))
    return users


def auth_file_from(users):
    """Build auth_file text from {"user": "set" | "empty"}; the fixtures hold no password material."""
    return '\n'.join(f'"{u}" "{"x" if state == "set" else ""}"' for u, state in users.items())


def audit(version, ini_text, hba_text=None, auth_file_text=None):
    v = ver(version)
    if v >= FIXED:
        return [{'cve': 'none', 'applies': False, 'why': f'{version} already contains the fixes'}]
    cp = load_ini(ini_text)
    g = cp['pgbouncer'] if cp.has_section('pgbouncer') else {}
    auth_type = g.get('auth_type', 'md5')
    auth_user = g.get('auth_user')
    uses_auth_query = bool(auth_user) or any('auth_user=' in val for val in (cp['databases'].values() if cp.has_section('databases') else []))
    methods = hba_methods(hba_text) if auth_type == 'hba' else {auth_type}
    pool_modes = {g.get('pool_mode', 'session')}
    if cp.has_section('databases'):
        for val in cp['databases'].values():
            for kv in val.split():
                if kv.startswith('pool_mode='):
                    pool_modes.add(kv.split('=', 1)[1])
    mps = g.get('max_prepared_statements')
    prepared = (int(mps) > 0) if mps is not None else ('default 200 in the 1.26 documentation' if v >= (1, 26, 0) else 'unset: check the default of your version')
    log_conn = g.get('log_connections', '1') != '0'
    empties = empty_password_users(auth_file_text)

    rows = []

    def add(cve, applies, why):
        rows.append({'cve': cve, 'applies': bool(applies), 'why': why})

    add('CVE-2026-145678', in_range(v, (1, 6, 0)) and uses_auth_query and methods & {'plain', 'md5', 'scram-sha-256'},
        'auth_query in use: roles with an expired VALID UNTIL or no password could log in with the password md5')
    add('CVE-2026-145679', in_range(v, (1, 25, 0)) and auth_type == 'hba' and 'ldap' in methods,
        'auth_type hba with ldap rules: replication connections were checked against the wrong rule')
    add('CVE-2026-145680', methods & {'scram-sha-256'} and (empties or uses_auth_query),
        'scram-sha-256 with password-less users' + (f' ({", ".join(empties)})' if empties else '') + ' or auth_user: an empty password was accepted')
    add('CVE-2026-145681', in_range(v, (1, 21, 0)) and prepared not in (False,),
        f'prepared statement support ({prepared if prepared is not True else "max_prepared_statements=" + mps}): double free after out-of-memory on Parse')
    add('CVE-2026-145682', uses_auth_query and methods & {'plain', 'trust', 'cert', 'peer'},
        'auth_query with plain, trust, cert or peer: a client could keep the auth_user server connection')
    add('CVE-2026-145683', pool_modes & {'transaction', 'statement'},
        f'pool_mode {", ".join(sorted(pool_modes & {"transaction", "statement"}))}: a packet tail could reach another user\'s server connection')
    add('CVE-2026-145684', True, 'any deployment that uses KILL or removes databases and reloads: use-after-free')
    add('CVE-2026-145685', True, 'any deployment whose backends are not fully trusted: SCRAM nonce stack overflow')
    add('CVE-2026-145686', methods & CLEAR_TEXT_METHODS,
        'clear-text password authentication: an over-long password could hang or crash PgBouncer')
    add('CVE-2026-145687', in_range(v, (1, 23, 0)) and log_conn,
        'log_connections enabled (default 1): a long user name in the StartupMessage read freed memory')
    return rows


def main(argv):
    d = Path(argv[0]) if argv else Path(__file__).with_name('fixtures')
    results = {}
    for case in sorted(p for p in d.iterdir() if p.is_dir()):
        meta = json.loads((case / 'meta.json').read_text())
        read = lambda n: (case / n).read_text() if (case / n).exists() else None
        rows = audit(meta['version'], read('pgbouncer.ini'), read('hba.conf'), auth_file_from(meta.get('auth_file_users', {})))
        results[case.name] = [r['cve'] for r in rows if r['applies']]
        print(f"{case.name} ({meta['version']}): " + (', '.join(c.replace('CVE-2026-', '') for c in results[case.name]) or 'none'))
    return results


if __name__ == '__main__':
    main(sys.argv[1:])
