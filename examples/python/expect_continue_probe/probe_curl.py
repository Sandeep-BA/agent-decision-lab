"""Time curl uploads against the three local servers. Author: Sandeep Belgavi. Loopback only, synthetic bodies.

Usage: python probe_curl.py [path-to-curl]   (default: curl on PATH, or the CURL environment variable)
Writes probe-output.json and prints one line per case. Timings depend on the machine; the recordings in
recorded/ were made on Windows 11 with CPython 3.13.5.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

from servers import MODES, start

SIZES = {'1000 B': 1000, '1 MiB - 1': 1024 * 1024 - 1, '1 MiB + 1': 1024 * 1024 + 1, '2 MiB': 2 * 1024 * 1024}
OPTIONS = {'default': [], 'header removed (-H "Expect:")': ['-H', 'Expect:'],
           '--expect100-timeout 0.2': ['--expect100-timeout', '0.2']}


def curl_binary():
    exe = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('CURL', 'curl')
    return shutil.which(exe) or exe


def run_curl(exe, port, path, extra):
    fmt = '%{time_pretransfer} %{time_starttransfer} %{time_total} %{http_code}'
    cmd = [exe, '-s', '-o', os.devnull, '-w', fmt, '--data-binary', '@' + path] + extra + [f'http://127.0.0.1:{port}/upload']
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=60).stdout.split()
    return {'time_pretransfer_s': float(out[0]), 'time_starttransfer_s': float(out[1]),
            'time_total_s': float(out[2]), 'http_code': out[3]}


def main():
    exe = curl_binary()
    version = subprocess.run([exe, '--version'], capture_output=True, text=True).stdout.splitlines()[0]
    tmp = tempfile.mkdtemp()
    files = {}
    for label, n in SIZES.items():
        files[label] = os.path.join(tmp, f'{n}.bin')
        with open(files[label], 'wb') as f:
            f.write(b'x' * n)
    result = {'curl': version, 'python': sys.version.split()[0], 'cases': []}
    for mode in MODES:
        srv, handler = start(mode)
        port = srv.server_address[1]
        for size in SIZES:
            for opt, extra in OPTIONS.items():
                if opt != 'default' and size != '2 MiB':
                    continue
                handler.seen.clear()
                r = run_curl(exe, port, files[size], extra)
                s = handler.seen[0] if handler.seen else {}
                r.update({'server': mode, 'body': size, 'curl_option': opt, 'server_saw_expect': s.get('expect'),
                          'server_read_body_bytes': s.get('body_bytes_read')})
                result['cases'].append(r)
                print(f"{mode:14} {size:10} {opt:30} start {r['time_starttransfer_s']:.3f}s total {r['time_total_s']:.3f}s "
                      f"HTTP {r['http_code']} expect={r['server_saw_expect']}")
        srv.shutdown()
        srv.server_close()
    shutil.rmtree(tmp)
    with open('probe-output.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(result, f, indent=1)
        f.write('\n')
    return result


if __name__ == '__main__':
    main()
