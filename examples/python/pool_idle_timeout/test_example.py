"""Rerun the idle-timeout probe on 127.0.0.1 and compare it with the recorded run. Author: Sandeep Belgavi."""
import json
import unittest

import probe


class IdleTimeout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_result = json.loads(json.dumps(probe.run()))
        with open('recorded-urllib3-2.8.0.json', encoding='utf-8') as f:
            cls.recorded = json.load(f)

    def outcome(self, i):
        return self.run_result['scenarios'][i]['second'], self.run_result['scenarios'][i]['requests_reaching_origin']

    def test_scenarios_match_recording(self):
        strip = lambda r: [{k: v for k, v in s.items()} for s in r['scenarios']]
        self.assertEqual(strip(self.run_result), strip(self.recorded))

    def test_clean_close_is_detected_before_reuse(self):
        self.assertEqual(self.outcome(0)[0]['status'], 200)
        self.assertEqual(self.outcome(1)[0]['status'], 200)

    def test_silent_drop_fails_without_retries(self):
        self.assertEqual(self.outcome(2), ({'error': 'MaxRetryError', 'reason': 'ProtocolError'}, 1))

    def test_retry_recovers_get_but_not_post(self):
        self.assertEqual(self.outcome(4)[0]['status'], 200)
        self.assertEqual(self.outcome(5)[0], {'error': 'ProtocolError', 'reason': 'NoneType'})

    def test_client_max_idle_below_path_timeout(self):
        self.assertEqual(self.outcome(6), ({'status': 200, 'body': {'served': 2}}, 2))


if __name__ == '__main__':
    unittest.main()
