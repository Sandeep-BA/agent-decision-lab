"""Offline tests for error-id redaction and the recorded ADK runs. Author: Sandeep Belgavi."""
import json, logging, os, unittest
from pathlib import Path
from unittest import mock
import example as ex

HERE = Path(__file__).resolve().parent
rec = lambda name: json.loads((HERE / name).read_text(encoding='utf-8'))


class RedactionTest(unittest.TestCase):
    def test_caller_gets_only_summary_and_id(self):
        d = ex.demo()
        for case in ('missing_config', 'bad_env', 'echo_payload'):
            self.assertEqual(d[case]['keys'], ['error', 'error_id'])
            self.assertEqual(d[case]['leaks_in_response'], [])
            self.assertTrue(d[case]['id_in_log'])
        self.assertTrue(d['log_has_path'])

    def test_debug_flag_restores_detail(self):
        with mock.patch.dict(os.environ, {ex.DEBUG_ENV: '1'}):
            body = ex.handle('missing_config', logging.getLogger('t.debug'))
        self.assertIn('refund-gateway.json', body['detail'])
        with mock.patch.dict(os.environ, {ex.DEBUG_ENV: 'no'}):
            self.assertNotIn('detail', ex.handle('missing_config', logging.getLogger('t.debug')))

    def test_relayed_structured_fields_are_not_covered_and_the_scan_finds_them(self):
        self.assertEqual(ex.demo()['relayed_event_leaks'], [('$.events[0].error_message', 'windows_path')])

    def test_scan_patterns(self):
        hits = lambda s: sorted(n for _, n in ex.scan_outgoing({'x': s}))
        self.assertEqual(hits('open /home/geetha/.config/x'), ['posix_path'])
        self.assertEqual(hits('missing REFUND_GATEWAY_TOKEN'), ['env_name'])
        self.assertEqual(hits('File "app.py", line 3'), ['python_frame'])
        self.assertEqual(hits('Tool execution failed.'), [])

    def test_recorded_parent_commit_returned_the_path(self):
        r = rec('recorded_656696c.json')['requests'][0]
        self.assertEqual(r['status'], 500)
        self.assertTrue(r['path_in_response'])
        self.assertTrue(r['detail'].startswith('Agent processing failed: [Errno 2]'))

    def test_recorded_fix_returned_summary_and_id_logged_under_the_same_id(self):
        f = rec('recorded_d61f428.json')
        a, b = f['requests']
        self.assertFalse(a['path_in_response'])
        self.assertRegex(a['detail'], r'^Agent processing failed\. \(error_id: [0-9a-f]{12}\)$')
        self.assertRegex(b['detail'], r'^Invalid base64 message data\. \(error_id: [0-9a-f]{12}\)$')
        ids = sorted([a['detail'][-13:-1], b['detail'][-13:-1]])
        self.assertEqual(ids, f['log_error_ids'])
        self.assertTrue(f['log_has_path'])

    def test_recorded_debug_flag_puts_the_path_back(self):
        self.assertTrue(rec('recorded_d61f428_debug.json')['requests'][0]['path_in_response'])


if __name__ == '__main__':
    unittest.main()
