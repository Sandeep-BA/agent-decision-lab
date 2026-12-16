"""Measure subprocess.run(timeout=...) when a grandchild holds the output pipe (Windows; uses tasklist and taskkill).

Author: Sandeep Belgavi. Usage: python probe_run_timeout.py   (set GSLEEP=20 for a longer grandchild)
"""
import json, os, platform, subprocess, sys, time

PY = sys.executable
SLEEP = int(os.environ.get("GSLEEP", "8"))
GRANDCHILD = f"import time; time.sleep({SLEEP})"
# child starts a grandchild that inherits stdout/stderr, then sleeps itself
CHILD = ("import subprocess, sys, time; "
         f"subprocess.Popen([sys.executable, '-c', {GRANDCHILD!r}]); "
         "print('child started', flush=True); time.sleep(60)")
CHILD_DEVNULL = ("import subprocess, sys, time; "
         f"subprocess.Popen([sys.executable, '-c', {GRANDCHILD!r}], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); "
         "print('child started', flush=True); time.sleep(60)")
SIMPLE = "import time; print('child started', flush=True); time.sleep(60)"


def alive_grandchildren(before):
    out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq python.exe', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout
    pids = {int(l.split('","')[1]) for l in out.strip().splitlines() if l.startswith('"')}
    return len(pids - before)


def pids_now():
    out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq python.exe', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout
    return {int(l.split('","')[1]) for l in out.strip().splitlines() if l.startswith('"')}


def case(name, code, capture, timeout=1.0, tree_kill=False):
    before = pids_now()
    t0 = time.perf_counter()
    outcome, captured = 'completed', None
    if not tree_kill:
        try:
            kw = {'capture_output': True, 'text': True} if capture else {'stdout': subprocess.DEVNULL, 'stderr': subprocess.DEVNULL}
            subprocess.run([PY, '-c', code], timeout=timeout, **kw)
        except subprocess.TimeoutExpired as e:
            outcome, captured = 'TimeoutExpired', (e.stdout or '').strip() if capture else None
    else:
        p = subprocess.Popen([PY, '-c', code], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            p.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], capture_output=True)
            out, _ = p.communicate()
            outcome, captured = 'TimeoutExpired (tree killed)', out.strip()
    elapsed = time.perf_counter() - t0
    time.sleep(0.5)
    left = alive_grandchildren(before)
    return {'case': name, 'outcome': outcome, 'seconds': round(elapsed, 2), 'captured': captured, 'python_left_running': left}


if __name__ == '__main__':
    res = {'python': platform.python_version(), 'os': platform.platform(), 'timeout_s': 1.0, 'grandchild_sleep_s': SLEEP, 'cases': []}
    res['cases'].append(case('child only, capture_output', SIMPLE, True))
    res['cases'].append(case('grandchild inherits pipe, capture_output', CHILD, True))
    res['cases'].append(case('grandchild inherits pipe, output to DEVNULL', CHILD, False))
    res['cases'].append(case('grandchild stdout DEVNULL, capture_output', CHILD_DEVNULL, True))
    res['cases'].append(case('grandchild inherits pipe, Popen + taskkill /T', CHILD, True, tree_kill=True))
    time.sleep(SLEEP)
    print(json.dumps(res, indent=1))
