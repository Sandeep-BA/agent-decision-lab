"""Author: Sandeep Belgavi. Pre-upgrade check for OPA v1.23.0, which roots a bundle at its .manifest.

Original example written from the OPA v1.23.0 release notes (2026-11-26) and PR 9459. It does not run
OPA. Give it the file list of a bundle directory or tarball (paths relative to the path you pass to
-b, or archive members) and how the bundle is loaded; it reports where the bundle root moves, which
files drop out, where data files land under data, and which signature entries no longer match.

Remote bundles downloaded by the bundle plugin keep the old loading behaviour with a warning in
v1.23.0; the release notes say they will fail in a future release, so the check reports them too.
"""
from __future__ import annotations

import json
import posixpath
import sys
from pathlib import Path

POLICY_SUFFIXES = ('.rego', '.json', '.yaml', '.yml')
ROOT_ONLY = ('.manifest', '.signatures.json', 'patch.json')


def data_path(rel: str) -> str:
    """data.json or data.yaml at dir/a/b maps to data.a.b (bundle file format)."""
    d = posixpath.dirname(rel)
    return 'data' + ('.' + d.replace('/', '.') if d else '')


def check(files: list[str], mode: str, signed: list[str] | None = None) -> dict:
    if mode not in ('directory', 'tarball', 'remote'):
        raise ValueError('mode must be directory, tarball or remote')
    files = [f.replace('\\', '/').removeprefix('./') for f in files]
    manifests = [f for f in files if posixpath.basename(f) == '.manifest']
    lookalikes = [f for f in files if f.endswith('.manifest') and posixpath.basename(f) != '.manifest']
    findings, errors = [], []
    dirs = sorted({posixpath.dirname(m) for m in manifests})
    if len(dirs) > 1:
        errors.append(f'manifests in more than one directory: {dirs} (rejected by v1.22.4 too; only the message changed)')
        root = None
    else:
        root = dirs[0] if dirs else ''
    for f in lookalikes:
        findings.append(f'{f} is no longer treated as a manifest (only files named exactly .manifest are)')
    if root and mode == 'tarball':
        errors.append(f'tarball has .manifest under {root}/ instead of the archive root; v1.23.0 rejects it when loaded from disk')
    if root and mode == 'remote':
        findings.append(f'remote bundle has .manifest under {root}/: still loaded with a warning in v1.23.0, will fail in a future release')
    moved = []
    if root is not None:
        prefix = root + '/' if root else ''
        for f in files:
            if f.endswith(POLICY_SUFFIXES) and prefix and not f.startswith(prefix) and mode == 'directory':
                moved.append(f)
                findings.append(f'{f} is above the bundle root {root}/ and is left out')
        for f in files:
            base = posixpath.basename(f)
            if base in ROOT_ONLY[1:] and posixpath.dirname(f) != root:
                errors.append(f'{f} must sit at the bundle root')
    data = {}
    for f in files:
        if posixpath.basename(f) in ('data.json', 'data.yaml', 'data.yml'):
            new = None
            if root is not None and (not root or f.startswith(root + '/')):
                new = data_path(f[len(root) + 1:] if root else f)
            data[f] = {'before': data_path(f), 'v1_23': new if not (root and mode == 'tarball') else 'rejected'}
    sig = []
    if signed is not None and root is not None:
        expected = {f[len(root) + 1:] if root else f for f in files if f.endswith(POLICY_SUFFIXES) and (not root or f.startswith(root + '/'))
                    and posixpath.basename(f) not in ROOT_ONLY}
        for name in signed:
            if '\\' in name:
                sig.append(f'{name}: signature names use / on every platform; re-sign')
            elif name not in expected:
                sig.append(f'{name}: not a bundle-root-relative file name; re-sign with opa sign on v1.23.0')
    return {'root': root, 'errors': errors, 'findings': findings, 'left_out': moved, 'data': data,
            'signature_problems': sig, 'ok': not errors and not sig and not moved}


def main(argv: list[str]) -> int:
    cases = json.loads(Path(__file__).with_name('cases.json').read_text(encoding='utf-8'))
    report = {name: check(c['files'], c['mode'], c.get('signed')) for name, c in cases.items()}
    print(json.dumps(report, indent=2))
    if '--write-expected' in argv:
        Path(__file__).with_name('expected.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    return 0 if '--strict' not in argv else int(not all(r['ok'] for r in report.values()))


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
