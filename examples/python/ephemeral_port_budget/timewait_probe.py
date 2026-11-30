"""Count TIME_WAIT sockets left by short-lived loopback connections. Author: Sandeep Belgavi.
Usage: python timewait_probe.py <port> <connections>"""
import json, platform, socket, subprocess, sys, threading, time

PORT, N = int(sys.argv[1]), int(sys.argv[2])
srv = socket.socket(); srv.bind(('127.0.0.1', PORT)); srv.listen(512)


def serve():
    while True:
        try:
            c, _ = srv.accept()
        except OSError:
            return
        data = c.recv(64)
        if data:
            c.sendall(b'ok')
        # the server waits for the client to close first, so TIME_WAIT lands on the client side
        try:
            c.recv(64)
        finally:
            c.close()


threading.Thread(target=serve, daemon=True).start()


def tw_counts():
    out = subprocess.run(['netstat', '-ano', '-p', 'TCP'], capture_output=True, text=True).stdout
    client = server = 0
    for line in out.splitlines():
        f = line.split()
        if len(f) >= 4 and f[3] == 'TIME_WAIT':
            if f[2].endswith(f':{PORT}'):
                client += 1   # local end is the client's ephemeral port
            elif f[1].endswith(f':{PORT}'):
                server += 1
    return client, server


before = tw_counts()
t0 = time.perf_counter()
for i in range(N):
    s = socket.create_connection(('127.0.0.1', PORT)); s.sendall(b'GET'); s.recv(8); s.close()
elapsed = time.perf_counter() - t0
after_new = tw_counts()
# Reuse: one connection, N request/response exchanges
r = socket.create_connection(('127.0.0.1', PORT))
srv2_note = 'reuse sends N small messages over one connection to a fresh server port'
r.close()
dyn = subprocess.run(['netsh', 'int', 'ipv4', 'show', 'dynamicport', 'tcp'], capture_output=True, text=True).stdout
print(json.dumps({'os': platform.platform(), 'python': platform.python_version(), 'connections': N, 'seconds': round(elapsed, 2),
                  'time_wait_client_side_before': before[0], 'time_wait_client_side_after': after_new[0],
                  'time_wait_server_side_after': after_new[1], 'dynamic_port_range': ' '.join(dyn.split())}, indent=1))
srv.close()
