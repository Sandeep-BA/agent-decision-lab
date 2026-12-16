"""Reproduce the etcd zero-length range_end authorization gap against local etcd binaries. Author: Sandeep Belgavi.

For each version: start a single-member etcd on loopback, create keys foo, goo, zoo, enable auth with a
user 'reader' that may read only the key 'foo', then send hand-encoded RangeRequest messages over gRPC
so that the range_end field is present on the wire with zero length. Prints JSON results.
Uses ports 23791 and 23801 and a throwaway data directory next to this file; never point it at a real cluster.
"""
import argparse, json, secrets, shutil, subprocess, sys, time
from pathlib import Path
import grpc

HERE = Path(__file__).resolve().parent
CLIENT, PEER = 23791, 23801
EP = f'127.0.0.1:{CLIENT}'


def varint(n):
    out = b''
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out += bytes([b | 0x80])
        else:
            return out + bytes([b])


def field(num, data):  # length-delimited field
    return varint((num << 3) | 2) + varint(len(data)) + data


def parse(buf):
    """Minimal protobuf parser: returns list of (field, wiretype, value)."""
    i, out = 0, []
    while i < len(buf):
        key, shift = 0, 0
        while True:
            b = buf[i]; i += 1; key |= (b & 0x7F) << shift; shift += 7
            if not b & 0x80:
                break
        f, wt = key >> 3, key & 7
        if wt == 0:
            v, shift = 0, 0
            while True:
                b = buf[i]; i += 1; v |= (b & 0x7F) << shift; shift += 7
                if not b & 0x80:
                    break
            out.append((f, wt, v))
        elif wt == 2:
            n, shift = 0, 0
            while True:
                b = buf[i]; i += 1; n |= (b & 0x7F) << shift; shift += 7
                if not b & 0x80:
                    break
            out.append((f, wt, buf[i:i + n])); i += n
        else:
            raise ValueError('wire type %d' % wt)
    return out


def keys_from_range_response(buf):
    keys = []
    for f, wt, v in parse(buf):
        if f == 2 and wt == 2:  # kvs
            for f2, wt2, v2 in parse(v):
                if f2 == 1:
                    keys.append(v2.decode())
    return keys


def ctl(binary, *args, user=None):
    cmd = [str(binary), f'--endpoints={EP}'] + (['--user', user] if user else []) + list(args)
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    return p.returncode, (p.stdout + p.stderr).strip()


def run(bindir):
    d = Path(bindir)
    exe = '.exe' if (d / 'etcd.exe').exists() else ''
    version = subprocess.run([str(d / ('etcd' + exe)), '--version'], capture_output=True, text=True).stdout.split()[2]
    data = HERE / f'data-{version}'
    root_pw, reader_pw = secrets.token_hex(8), secrets.token_hex(8)  # throwaway, generated per run
    shutil.rmtree(data, ignore_errors=True)
    proc = subprocess.Popen([str(d / ('etcd' + exe)), '--name', 'p', '--data-dir', str(data),
                             '--listen-client-urls', f'http://{EP}', '--advertise-client-urls', f'http://{EP}',
                             '--listen-peer-urls', f'http://127.0.0.1:{PEER}', '--initial-advertise-peer-urls', f'http://127.0.0.1:{PEER}',
                             '--initial-cluster', f'p=http://127.0.0.1:{PEER}', '--log-level', 'error'],
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    res = {'version': version, 'pid': proc.pid}
    try:
        etcdctl = d / ('etcdctl' + exe)
        for _ in range(50):
            if ctl(etcdctl, 'endpoint', 'health')[0] == 0:
                break
            time.sleep(0.2)
        for k in ('foo', 'goo', 'zoo'):
            ctl(etcdctl, 'put', k, 'value-of-' + k)
        setup = [ctl(etcdctl, 'user', 'add', 'root:' + root_pw), ctl(etcdctl, 'role', 'add', 'root'), ctl(etcdctl, 'user', 'grant-role', 'root', 'root'),
                 ctl(etcdctl, 'role', 'add', 'foo-reader'), ctl(etcdctl, 'role', 'grant-permission', 'foo-reader', 'read', 'foo'),
                 ctl(etcdctl, 'user', 'add', 'reader:' + reader_pw), ctl(etcdctl, 'user', 'grant-role', 'reader', 'foo-reader'),
                 ctl(etcdctl, 'auth', 'enable')]
        res['setup_exit_codes'] = [c for c, _ in setup]
        ch = grpc.insecure_channel(EP)
        auth = ch.unary_unary('/etcdserverpb.Auth/Authenticate', request_serializer=None, response_deserializer=None)
        token = [v for f, wt, v in parse(auth(field(1, b'reader') + field(2, reader_pw.encode()), timeout=10)) if f == 2][0].decode()
        rng = ch.unary_unary('/etcdserverpb.KV/Range', request_serializer=None, response_deserializer=None)
        cases = {
            'key foo, range_end absent': field(1, b'foo'),
            'key foo, range_end present and empty': field(1, b'foo') + field(2, b''),
            'key foo, range_end "\\x00"': field(1, b'foo') + field(2, b'\x00'),
            'key foo, range_end "fop" (prefix foo)': field(1, b'foo') + field(2, b'fop'),
        }
        out = {}
        for name, body in cases.items():
            try:
                out[name] = {'ok': True, 'keys': keys_from_range_response(rng(body, metadata=[('token', token)], timeout=10))}
            except grpc.RpcError as e:
                out[name] = {'ok': False, 'code': e.code().name, 'detail': e.details()}
        res['cases'] = out
        res['etcdctl_get_foo_as_reader'] = ctl(etcdctl, 'get', 'foo', user='reader:' + reader_pw)
        res['etcdctl_get_goo_as_reader'] = ctl(etcdctl, 'get', 'goo', user='reader:' + reader_pw)
        ch.close()
    finally:
        proc.kill(); proc.wait(timeout=20)
        time.sleep(1)
        shutil.rmtree(data, ignore_errors=True)
    return res


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='Run against one or more directories that contain etcd and etcdctl.')
    ap.add_argument('bindir', nargs='+')
    results = [run(b) for b in ap.parse_args().bindir]
    print(json.dumps(results, indent=2))
