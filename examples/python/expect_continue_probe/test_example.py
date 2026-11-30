"""Tests for the Expect: 100-continue example. Author: Sandeep Belgavi. Standard library only.

The raw-socket tests need nothing else. The curl tests run only when a curl binary is found (PATH or CURL) and
check timing classes with wide margins, not exact durations.
"""
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

from raw_client import first_response, interim_answers
from servers import start

HERE = Path(__file__).resolve().parent
CURL = shutil.which(os.environ.get('CURL', 'curl'))


class InterimResponses(unittest.TestCase):
    def test_pinned_interim_answers(self):
        self.assertEqual(interim_answers(), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))

    def test_small_body_is_invited_even_by_the_rejecting_server(self):
        srv, _ = start('rejects_early')
        try:
            line, _ = first_response(srv.server_address[1], 1000)
        finally:
            srv.shutdown(); srv.server_close()
        self.assertEqual(line, 'HTTP/1.1 100 Continue')

    def test_without_the_header_nobody_answers_before_the_body(self):
        srv, _ = start('sends_100')
        try:
            line, _ = first_response(srv.server_address[1], 2 * 1024 * 1024, expect=False)
        finally:
            srv.shutdown(); srv.server_close()
        self.assertIsNone(line)


@unittest.skipUnless(CURL, 'curl not found on PATH (set CURL to a curl binary to run these)')
class CurlTimings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cwd = os.getcwd()
        os.chdir(HERE)
        try:
            out = subprocess.run([sys.executable, 'probe_curl.py', CURL], capture_output=True, text=True, check=True, timeout=300)
            cls.cases = json.loads((HERE / 'probe-output.json').read_text(encoding='utf-8'))['cases']
        finally:
            (HERE / 'probe-output.json').unlink(missing_ok=True)
            os.chdir(cwd)

    def case(self, server, body, option='default'):
        return next(c for c in self.cases if c['server'] == server and c['body'] == body and c['curl_option'] == option)

    def test_one_mebibyte_or_less_sends_no_expectation(self):
        for body in ('1000 B', '1 MiB - 1'):
            c = self.case('never_answers', body)
            self.assertIsNone(c['server_saw_expect'], body)
            self.assertLess(c['time_starttransfer_s'], 0.5, body)

    def test_silent_server_costs_about_one_second(self):
        for body in ('1 MiB + 1', '2 MiB'):
            c = self.case('never_answers', body)
            self.assertEqual(c['server_saw_expect'], '100-continue')
            self.assertGreaterEqual(c['time_starttransfer_s'], 0.9, body)
            self.assertEqual(c['http_code'], '201')

    def test_removing_the_header_or_answering_100_removes_the_wait(self):
        self.assertLess(self.case('never_answers', '2 MiB', 'header removed (-H "Expect:")')['time_starttransfer_s'], 0.5)
        self.assertLess(self.case('sends_100', '2 MiB')['time_starttransfer_s'], 0.5)

    def test_shorter_timeout_shortens_the_wait(self):
        t = self.case('never_answers', '2 MiB', '--expect100-timeout 0.2')['time_starttransfer_s']
        self.assertGreaterEqual(t, 0.15)
        self.assertLess(t, 0.7)

    def test_without_the_expectation_the_limit_costs_the_whole_upload(self):
        c = self.case('rejects_early', '2 MiB', 'header removed (-H "Expect:")')
        self.assertEqual(c['http_code'], '413')
        self.assertEqual(c['server_read_body_bytes'], 2 * 1024 * 1024)

    def test_early_rejection_never_receives_the_body(self):
        c = self.case('rejects_early', '2 MiB')
        self.assertEqual(c['http_code'], '413')
        self.assertEqual(c['server_read_body_bytes'], 0)
        self.assertLess(c['time_total_s'], 0.5)


if __name__ == '__main__':
    unittest.main()
