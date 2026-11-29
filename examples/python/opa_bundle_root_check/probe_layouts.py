"""Author: Sandeep Belgavi. Run OPA v1.22.4 and v1.23.0 (checksum-verified release binaries) on synthetic bundle layouts.
Usage: python probe_layouts.py <folder with v1.22.4/opa.exe and v1.23.0/opa.exe>"""
import io, json, shutil, subprocess, tarfile, sys
from pathlib import Path

BASE = Path(sys.argv[1] if len(sys.argv) > 1 else '.').resolve()  # holds v1.22.4/opa.exe and v1.23.0/opa.exe
W = BASE / 'work'
shutil.rmtree(W, ignore_errors=True)
W.mkdir()
REGO = 'package bookstore.returns\n\nimport rego.v1\n\nallow if input.days_since_delivery <= data.limits.refund_days\n'
MANIFEST = json.dumps({'roots': ['']})


def write(p, s):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding='utf-8', newline='\n')


# 1. Tarball from the release notes: members under bundle/
tb = W / 'nested.tar.gz'
with tarfile.open(tb, 'w:gz') as t:
    for name, s in [('bundle/.manifest', MANIFEST), ('bundle/data.json', '{"limits": {"refund_days": 14}}'), ('bundle/authz.rego', REGO)]:
        b = s.encode(); ti = tarfile.TarInfo(name); ti.size = len(b); t.addfile(ti, io.BytesIO(b))
# 2. Directory with a nested manifest and files above it
d = W / 'store'
write(d / 'policies' / '.manifest', MANIFEST)
write(d / 'policies' / 'orders' / 'data.json', '{"max_items": 20}')
write(d / 'policies' / 'authz.rego', REGO)
write(d / 'data.json', '{"limits": {"refund_days": 30}}')
write(d / 'shared' / 'helpers.rego', 'package bookstore.helpers\n\nimport rego.v1\n\nlabel := "shared"\n')
# 3. Directory with a second manifest in test fixtures
f = W / 'withfixture'
write(f / '.manifest', MANIFEST)
write(f / 'authz.rego', REGO)
write(f / 'data.json', '{"limits": {"refund_days": 14}}')
write(f / 'tests' / 'fixtures' / '.manifest', MANIFEST)
write(f / 'tests' / 'fixtures' / 'data.json', '{"sample": true}')
# 4. Signed with 1.22.4 at a parent path, verified by both versions
s = W / 'signed'
write(s / 'bundle' / '.manifest', MANIFEST)
write(s / 'bundle' / 'authz.rego', REGO)
write(s / 'bundle' / 'data.json', '{"limits": {"refund_days": 14}}')

write(W / 'in.json', '{"days_since_delivery": 10}')
results = {}


def run(ver, args, cwd=W):
    exe = BASE / ver / 'opa.exe'
    p = subprocess.run([str(exe)] + args, cwd=cwd, capture_output=True, text=True)
    out = (p.stdout + p.stderr).strip()
    return {'exit': p.returncode, 'out': out[:900]}


for ver in ('v1.22.4', 'v1.23.0'):
    r = {}
    r['tarball_eval'] = run(ver, ['eval', '-b', 'nested.tar.gz', '--format', 'json', 'data'])
    r['nested_dir_eval'] = run(ver, ['eval', '-b', 'store', '--format', 'json', 'data'])
    r['fixture_dir_eval'] = run(ver, ['eval', '-b', 'withfixture', '--format', 'json', 'data'])
    r['nested_dir_decision'] = run(ver, ['eval', '-b', 'store', '-i', 'in.json', '--format', 'raw', 'data.bookstore.returns.allow'])
    r['nested_dir_build'] = run(ver, ['build', '-b', 'store', '-o', str(W / ('store-' + ver + '.tar.gz'))])
    results[ver] = r

# sign with 1.22.4 (HS256 shared secret, synthetic), then verify with both
sig = run('v1.22.4', ['sign', '--signing-alg', 'HS256', '--signing-key', 'synthetic-demo-secret', '--bundle', 'signed/bundle'])
results['sign_v1.22.4'] = sig
shutil.move(str(W / '.signatures.json'), str(s / 'bundle' / '.signatures.json')) if (W / '.signatures.json').exists() else None
for ver in ('v1.22.4', 'v1.23.0'):
    results[ver]['verify_old_signature'] = run(ver, ['build', '-b', 'signed/bundle', '--verification-key', 'synthetic-demo-secret',
                                                     '--signing-alg', 'HS256', '-o', str(W / ('verified-' + ver + '.tar.gz'))])
sigfile = s / 'bundle' / '.signatures.json'
results['old_signature_file_names'] = None
if sigfile.exists():
    import base64
    tok = json.loads(sigfile.read_text())['signatures'][0].split('.')[1]
    payload = json.loads(base64.urlsafe_b64decode(tok + '=' * (-len(tok) % 4)))
    results['old_signature_file_names'] = [x['name'] for x in payload['files']]
print(json.dumps(results, indent=1))
(BASE / 'opa_probe.json').write_text(json.dumps(results, indent=1), encoding='utf-8')
