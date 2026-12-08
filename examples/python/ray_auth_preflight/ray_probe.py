"""Ray 2.61.0 local probe on Windows: token creation and RAY_AUTH_MODE validation. Author: Sandeep Belgavi.
Runs each case in a child process whose home directory is a fresh temp folder."""
import json, os, subprocess, sys, tempfile, textwrap
from pathlib import Path

CHILD = textwrap.dedent('''
    import os, json, pathlib, sys
    out = {}
    try:
        import ray
        ray.init(num_cpus=1, include_dashboard=False, log_to_driver=False)
        out["init"] = "ok"
        ray.shutdown()
    except Exception as e:
        out["init"] = type(e).__name__ + ": " + str(e)[:300]
    tok = pathlib.Path(os.path.expanduser("~")) / ".ray" / "auth_token"
    out["token_file"] = tok.exists()
    out["token_chars"] = len(tok.read_text().strip()) if tok.exists() else 0
    print(json.dumps(out))
''')

def case(label, env_extra):
    home = tempfile.mkdtemp(prefix='rayhome-')
    env = dict(os.environ, USERPROFILE=home, HOME=home, RAY_USAGE_STATS_ENABLED='0', **env_extra)
    for k in [k for k in env if k.startswith('RAY_AUTH') and k not in env_extra]:
        env.pop(k)
    p = subprocess.run([sys.executable, '-c', CHILD], env=env, capture_output=True, text=True, timeout=300)
    line = (p.stdout.strip().splitlines() or ['{}'])[-1]
    try:
        res = json.loads(line)
    except ValueError:
        res = {'raw': p.stdout[-300:], 'stderr': p.stderr[-500:]}
    return {'case': label, 'env': env_extra, 'exit': p.returncode, **res}

if __name__ == '__main__':
    import ray
    rows = [case('default (no RAY_AUTH_MODE)', {}), case('RAY_AUTH_MODE=disabled', {'RAY_AUTH_MODE': 'disabled'}),
            case('RAY_AUTH_MODE=off', {'RAY_AUTH_MODE': 'off'}), case('RAY_AUTH_MODE empty', {'RAY_AUTH_MODE': ''})]
    print(json.dumps({'ray': ray.__version__, 'python': sys.version.split()[0], 'platform': sys.platform, 'rows': rows}, indent=1))
