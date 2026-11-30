"""Audit a microVM sandbox host against the conditions the PwnEscape write-up depended on. Author: Sandeep Belgavi.

Reads a host inventory (JSON you collect yourself; two synthetic hosts are included) and reports findings:
host kernel fix evidence for CVE-2026-99999 (upstream commit 6785011f8b16 or a vendor advisory you trust),
whether each Firecracker process runs under the jailer as a non-root, per-VM user with default seccomp,
cgroup limits, and long-lived secrets visible on the host. It does not scan or exploit anything, and a kernel
version string alone is never treated as proof, because distributions backport fixes. Standard library only.
"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIX_COMMIT = '6785011f8b16'
SECRET_NAME = re.compile(r'(?i)(secret|token|password|passwd|api[_-]?key|private[_-]?key|credentials)')


def audit(host):
    f = []
    k = host['kernel']
    if FIX_COMMIT in k.get('changelog_commits', []) or k.get('vendor_advisory_fixed'):
        f.append(('ok', 'kernel', f"fix evidence for CVE-2026-99999: {k.get('vendor_advisory_fixed') or 'commit ' + FIX_COMMIT}"))
    else:
        f.append(('critical', 'kernel', f"no evidence that {k['release']} contains {FIX_COMMIT}; a version number alone is not proof"))
    uids = []
    for p in host['firecracker_processes']:
        name = p['vm_id']
        if p.get('parent') != 'jailer':
            f.append(('critical', name, 'Firecracker not started by the jailer (no chroot, namespaces or privilege drop)'))
        if p.get('uid', 0) == 0:
            f.append(('critical', name, 'Firecracker runs as root; a compromised VMM holds root on the host'))
        uids.append(p.get('uid', 0))
        args = p.get('args', [])
        if '--no-seccomp' in args:
            f.append(('critical', name, 'seccomp disabled with --no-seccomp'))
        elif '--seccomp-filter' in args:
            f.append(('warning', name, 'custom seccomp filter: review it against the default filters'))
        if not p.get('chroot'):
            f.append(('high', name, 'no chroot directory recorded'))
        if not p.get('netns'):
            f.append(('warning', name, 'no dedicated network namespace'))
        missing = [c for c in ('memory.max', 'cpu.max', 'pids.max') if c not in p.get('cgroup', {})]
        if missing:
            f.append(('warning', name, 'cgroup limits missing: ' + ', '.join(missing)))
    dup = sorted({u for u in uids if uids.count(u) > 1 and u != 0})
    if dup:
        f.append(('warning', 'host', f'VMs share uid(s) {dup}; one escape reaches the other VMs files'))
    for proc in host.get('host_processes', []):
        for var in proc.get('env', []):
            if SECRET_NAME.search(var):
                f.append(('high', 'secrets', f"{proc['name']} exposes {var} in its environment on a guest-running host"))
    for path in host.get('readable_files', []):
        if SECRET_NAME.search(path) or path.endswith(('.pem', '.key')):
            f.append(('high', 'secrets', f'{path} is readable on a guest-running host'))
    rank = {'critical': 0, 'high': 1, 'warning': 2, 'ok': 3}
    f.sort(key=lambda x: (rank[x[0]], x[1], x[2]))
    worst = f[0][0] if f else 'ok'
    return {'host': host['name'], 'worst': worst, 'findings': [{'severity': s, 'scope': w, 'detail': d} for s, w, d in f]}


def main(paths):
    return [audit(json.loads(Path(p).read_text(encoding='utf-8'))) for p in paths]


if __name__ == '__main__':
    files = sys.argv[1:] or [str(HERE / 'fixtures' / 'lab-host-no-jailer.json'), str(HERE / 'fixtures' / 'jailed-host.json')]
    print(json.dumps(main(files), indent=2))
