"""Tests: the bounded helper returns near its deadline and leaves no process; plain run waits for the grandchild on Windows.

Author: Sandeep Belgavi. Takes about 10 seconds.
"""
import os
import subprocess
import sys
import time
import unittest
import uuid

from bounded import WINDOWS, run_bounded


def tagged(seconds, tag):
    """Child + grandchild; both carry a unique tag in their command line so the test can look for survivors."""
    gc = f'import time; TAG={tag!r}; time.sleep({seconds})'
    code = (f'import subprocess, sys, time; TAG={tag!r}; '
            f'subprocess.Popen([sys.executable, "-c", {gc!r}]); '
            'print("child started", flush=True); time.sleep(60)')
    return [sys.executable, '-c', code]


def survivors(tag):
    if WINDOWS:
        ps = ['powershell', '-NoProfile', '-Command',
              f"@(Get-CimInstance Win32_Process | Where-Object {{ $_.CommandLine -like '*{tag}*' -and $_.Name -eq 'python.exe' }}).Count"]
        out = subprocess.run(ps, capture_output=True, text=True).stdout.strip()
        return int(out or 0)
    out = subprocess.run(['pgrep', '-f', tag], capture_output=True, text=True).stdout.split()
    return len(out)


class BoundedTest(unittest.TestCase):
    def test_bounded_returns_on_time_and_kills_the_tree(self):
        tag = uuid.uuid4().hex
        t0 = time.perf_counter()
        with self.assertRaises(TimeoutError) as cm:
            run_bounded(tagged(20, tag), timeout=1)
        self.assertLess(time.perf_counter() - t0, 3.0)
        self.assertIn('child started', str(cm.exception))
        time.sleep(0.5)
        self.assertEqual(survivors(tag), 0)

    def test_completed_command_returns_output(self):
        rc, out, _ = run_bounded([sys.executable, '-c', 'print("done")'], timeout=10)
        self.assertEqual((rc, out.strip()), (0, 'done'))

    @unittest.skipUnless(WINDOWS, 'the stretched timeout is the Windows branch of subprocess.run')
    def test_plain_run_waits_for_the_grandchild(self):
        tag = uuid.uuid4().hex
        t0 = time.perf_counter()
        with self.assertRaises(subprocess.TimeoutExpired) as cm:
            subprocess.run(tagged(4, tag), capture_output=True, text=True, timeout=1)
        elapsed = time.perf_counter() - t0
        self.assertGreaterEqual(elapsed, 3.5)
        self.assertIsInstance(cm.exception.stdout, str)   # documented as bytes; str on Windows with text=True


if __name__ == '__main__':
    unittest.main()
