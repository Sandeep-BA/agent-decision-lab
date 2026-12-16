"""Measure which second bind() succeeds on this machine, per socket option and address.
Author: Sandeep Belgavi.

A first process binds a TCP socket (and listens), then a second, separate process
tries to bind the same port. Both run as the current user. Nothing leaves loopback
except a wildcard bind, which only reserves a local port; no traffic is sent.

Usage: python bind_probe.py [--json out.json]
"""
import json, os, platform, socket, subprocess, sys, time

OPTS = ['default', 'reuseaddr', 'exclusive']
ADDRS = {'wildcard': '0.0.0.0', 'specific': '127.0.0.1'}


def make_socket(opt):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if opt == 'reuseaddr':
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    elif opt == 'exclusive':
        if not hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            raise OSError('SO_EXCLUSIVEADDRUSE is Windows only')
        s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    return s


def try_bind(opt, addr, port):
    """Run in the second process: print Success, INUSE, ACCESS or another error name."""
    try:
        s = make_socket(opt)
        s.bind((addr, port))
        s.listen(1)
        print('Success')
    except OSError as e:
        code = getattr(e, 'winerror', None) or e.errno
        names = {10048: 'INUSE', 10013: 'ACCESS', 98: 'INUSE', 13: 'ACCESS', 48: 'INUSE'}
        print(names.get(code, f'ERR{code}'))


def hold(opt, addr):
    """Run in the first process: bind port 0, report the port, keep it until stdin closes."""
    s = make_socket(opt)
    s.bind((addr, 0))
    s.listen(1)
    print(s.getsockname()[1], flush=True)
    sys.stdin.read()


def matrix():
    rows = []
    for o1 in OPTS:
        for a1 in ADDRS:
            for o2 in OPTS:
                for a2 in ADDRS:
                    try:
                        h = subprocess.Popen([sys.executable, __file__, '--hold', o1, ADDRS[a1]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
                        port = int(h.stdout.readline())
                    except ValueError:
                        rows.append((o1, a1, o2, a2, 'first-bind-failed')); h.kill(); continue
                    r = subprocess.run([sys.executable, __file__, '--try', o2, ADDRS[a2], str(port)], capture_output=True, text=True)
                    rows.append((o1, a1, o2, a2, r.stdout.strip() or r.stderr.strip()[-60:]))
                    h.stdin.close(); h.wait(timeout=10)
    return rows


if __name__ == '__main__':
    if sys.argv[1:2] == ['--hold']:
        hold(sys.argv[2], sys.argv[3]); sys.exit()
    if sys.argv[1:2] == ['--try']:
        try_bind(sys.argv[2], sys.argv[3], int(sys.argv[4])); sys.exit()
    rows = matrix()
    print(f'{platform.system()} {platform.release()} {platform.version()} Python {platform.python_version()}')
    print(f'{"first":22} {"second":22} result')
    for o1, a1, o2, a2, res in rows:
        print(f'{o1 + "/" + a1:22} {o2 + "/" + a2:22} {res}')
    if '--json' in sys.argv:
        out = sys.argv[sys.argv.index('--json') + 1]
        with open(out, 'w', encoding='utf-8') as f:
            json.dump({'platform': platform.platform(), 'python': platform.python_version(),
                       'rows': [dict(zip(['first_opt', 'first_addr', 'second_opt', 'second_addr', 'result'], r)) for r in rows]}, f, indent=1)
