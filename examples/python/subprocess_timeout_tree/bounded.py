"""run_bounded: a subprocess call whose timeout ends the whole process tree and returns on time.

Author: Sandeep Belgavi. Windows uses taskkill /T /F; POSIX starts the child in its own session and kills the group.
Usage: python bounded.py   (runs a child that starts a 20 s grandchild, with a 1 s timeout)
"""
import os
import signal
import subprocess
import sys
import time

WINDOWS = os.name == 'nt'


def _kill_tree(p):
    if WINDOWS:
        subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], capture_output=True)
    else:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def run_bounded(cmd, timeout, grace=5):
    kw = {} if WINDOWS else {'start_new_session': True}
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, **kw)
    try:
        out, err = p.communicate(timeout=timeout)
        return p.returncode, out, err
    except subprocess.TimeoutExpired:
        _kill_tree(p)
        try:
            out, err = p.communicate(timeout=grace)
        except subprocess.TimeoutExpired:
            p.kill()
            out, err = '', ''
        raise TimeoutError(f'{cmd[0]} exceeded {timeout}s; partial output {(out or "")[-200:]!r}')


def child_with_grandchild(seconds):
    """A command whose child starts a grandchild that inherits stdout and sleeps."""
    gc = f'import time; time.sleep({seconds})'
    code = ('import subprocess, sys, time; '
            f'subprocess.Popen([sys.executable, "-c", {gc!r}]); '
            'print("child started", flush=True); time.sleep(60)')
    return [sys.executable, '-c', code]


if __name__ == '__main__':
    t0 = time.perf_counter()
    try:
        run_bounded(child_with_grandchild(20), timeout=1)
    except TimeoutError as e:
        print(f'TimeoutError after {time.perf_counter() - t0:.2f} s: {e}')
