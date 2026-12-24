"""Tests for preflight.py and the recorded MLflow runs. Author: Sandeep Belgavi. Run: python -m unittest -v"""
import json
import unittest
from pathlib import Path

from preflight import SAMPLE_CLIENT, find_surrogates, reads_stack_trace

HERE = Path(__file__).resolve().parent
OLD = json.loads((HERE / 'measured_3_18_2.json').read_text())
NEW = json.loads((HERE / 'measured_3_19_0.json').read_text())


class Preflight(unittest.TestCase):
    def test_lone_surrogates(self):
        self.assertEqual(find_surrogates('{"key": "channel", "value": "bad\\ud800value"}'), ['value'])
        self.assertEqual(find_surrogates('{"key": "bad\\udc00key"}'), ['key'])
        self.assertEqual(find_surrogates('{"tags": [{"value": "x\\ud800"}]}'), ['tags.0.value'])

    def test_valid_pairs_and_plain_text_pass(self):
        self.assertEqual(find_surrogates('{"value": "Geetha \\ud83d\\ude00"}'), [])
        self.assertEqual(find_surrogates('{"value": "Jenya"}'), [])

    def test_stack_trace_readers(self):
        self.assertEqual(reads_stack_trace(SAMPLE_CLIENT), [3, 4])
        self.assertEqual(reads_stack_trace('message = body["message"]\n'), [])


class RecordedRuns(unittest.TestCase):
    def test_versions(self):
        self.assertEqual((OLD['mlflow'], NEW['mlflow']), ('3.18.2', '3.19.0'))

    def test_scoring_errors_lose_stack_trace(self):
        self.assertTrue(OLD['invocations']['has_stack_trace'])
        self.assertTrue(OLD['invocations']['stack_trace_mentions_site_packages'])
        self.assertFalse(NEW['invocations']['has_stack_trace'])
        self.assertEqual((OLD['invocations']['status'], NEW['invocations']['status']), (400, 400))

    def test_surrogate_in_tag_value_was_silent_now_rejected(self):
        self.assertEqual(OLD['set_tag_surrogate_in_value']['status'], 200)
        self.assertEqual(OLD['set_tag_surrogate_in_value']['stored_channel_tag'], [{'key': 'channel', 'value': ''}])
        self.assertEqual(NEW['set_tag_surrogate_in_value']['status'], 400)
        self.assertEqual(NEW['set_tag_surrogate_in_value']['stored_channel_tag'], [])

    def test_surrogate_in_key_error_message_changed(self):
        self.assertIn("parameter 'key'", OLD['set_tag_unpaired_surrogate']['body'])
        self.assertIn('Unpaired surrogate at SetTag.key', NEW['set_tag_unpaired_surrogate']['body'])

    def test_type_errors_unchanged(self):
        self.assertEqual(OLD['runs_search_string_for_int']['status'], NEW['runs_search_string_for_int']['status'])


if __name__ == '__main__':
    unittest.main()
