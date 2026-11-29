"""Author: Sandeep Belgavi. Tests for the decision-event upcaster chain."""
import copy
import json
import unittest
from pathlib import Path

from example import LATEST, UNKNOWN, project, upcast

EVENTS = json.loads(Path(__file__).with_name('events.json').read_text(encoding='utf-8'))


class UpcasterTest(unittest.TestCase):
    def test_every_stored_event_reaches_latest(self):
        for e in EVENTS:
            self.assertEqual(upcast(e)['version'], LATEST)

    def test_v1_amount_becomes_exact_cents(self):
        self.assertEqual(upcast(EVENTS[0])['data']['amount_cents'], 1250)
        self.assertEqual(upcast(EVENTS[1])['data']['amount_cents'], 435)  # int(float('4.35') * 100) is 434

    def test_missing_facts_are_marked_unknown_not_invented(self):
        d = upcast(EVENTS[0])['data']
        self.assertEqual(d['model'], {'id': UNKNOWN, 'prompt_version': UNKNOWN})
        self.assertEqual(d['evidence'], [])
        self.assertEqual(upcast(EVENTS[2])['data']['model']['id'], 'helpdesk-model-a')

    def test_stored_event_is_not_mutated(self):
        before = copy.deepcopy(EVENTS)
        for e in EVENTS:
            upcast(e)
        self.assertEqual(EVENTS, before)

    def test_upcasting_is_deterministic_and_latest_is_identity(self):
        self.assertEqual(upcast(EVENTS[0]), upcast(EVENTS[0]))
        self.assertEqual(upcast(EVENTS[3]), EVENTS[3])

    def test_newer_event_than_reader_is_refused(self):
        with self.assertRaises(ValueError):
            upcast(dict(EVENTS[3], version=4))
        with self.assertRaises(ValueError):
            upcast(dict(EVENTS[0], version=None))

    def test_projection_matches_recorded_view(self):
        expected = json.loads(Path(__file__).with_name('expected.json').read_text(encoding='utf-8'))
        self.assertEqual(project(EVENTS), expected)
        self.assertEqual(expected['refund_cents_by_case']['CASE-4201'], 1550)
        self.assertEqual(expected['decisions_without_prompt_version'], 3)


if __name__ == '__main__':
    unittest.main()
