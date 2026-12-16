"""Which process accepts a loopback connection after a second bind succeeds?
Author: Sandeep Belgavi.

The first process (the "service") listens on a wildcard or specific address. A second
process (the "intruder") binds the same port with the chosen option. A client then
connects to 127.0.0.1:port and reads one line naming whoever accepted it.

Usage: python receiver_probe.py
"""
import socket, subprocess, sys

CASES = [
    ('service on 0.0.0.0, intruder 127.0.0.1 with no option', 'default', '0.0.0.0', 'default', '127.0.0.1'),
    ('service on 0.0.0.0, intruder 127.0.0.1 with SO_REUSEADDR', 'default', '0.0.0.0', 'reuseaddr', '127.0.0.1'),
    ('service on 0.0.0.0 with SO_EXCLUSIVEADDRUSE, intruder 127.0.0.1 with SO_REUSEADDR', 'exclusive', '0.0.0.0', 'reuseaddr', '127.0.0.1'),
    ('service on 127.0.0.1, intruder 0.0.0.0 with no option', 'default', '127.0.0.1', 'default', '0.0.0.0'),
]


def sock(opt):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if opt == 'reuseaddr':
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    if opt == 'exclusive':
        s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    return s


def serve(name, opt, addr, port):
    s = sock(opt)
    try:
        s.bind((addr, port)); s.listen(4)
    except OSError as e:
        print('bind-failed', getattr(e, 'winerror', e.errno), flush=True); return
    print(s.getsockname()[1], flush=True)
    s.settimeout(5)
    try:
        c, _ = s.accept(); c.sendall((name + '\n').encode()); c.close()
    except socket.timeout:
        pass


if __name__ == '__main__':
    if sys.argv[1:2] == ['--serve']:
        serve(sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5])); sys.exit()
    for label, o1, a1, o2, a2 in CASES:
        svc = subprocess.Popen([sys.executable, __file__, '--serve', 'service', o1, a1, '0'], stdout=subprocess.PIPE, text=True)
        port = int(svc.stdout.readline())
        intr = subprocess.Popen([sys.executable, __file__, '--serve', 'intruder', o2, a2, str(port)], stdout=subprocess.PIPE, text=True)
        status = intr.stdout.readline().strip()
        c = socket.create_connection(('127.0.0.1', port), timeout=5)
        who = c.makefile().readline().strip(); c.close()
        print(f'{label}: second bind {"ok" if status.isdigit() else status}; 127.0.0.1:{port} accepted by {who}')
        for p in (svc, intr):
            try:
                p.wait(timeout=8)
            except subprocess.TimeoutExpired:
                p.kill()
