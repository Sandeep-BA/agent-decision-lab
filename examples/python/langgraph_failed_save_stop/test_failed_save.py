"""Tests for the failed-save probe. Author: Sandeep Belgavi."""
import asyncio
import importlib.metadata as md
import json
import unittest
from pathlib import Path

import failed_save

VERSION = md.version('langgraph')


class FailedSaveTests(unittest.TestCase):
    def run_one(self, **kw):
        return asyncio.run(failed_save.run(**kw))

    def test_matches_recorded_output_for_this_version(self):
        path = Path(__file__).with_name(f'expected_output_{VERSION}.json')
        if not path.exists():
            self.skipTest(f'no recording for langgraph {VERSION}')
        recorded = json.loads(path.read_text(encoding='utf-8'))
        for name, kw in failed_save.SCENARIOS:
            self.assertEqual(recorded['scenarios'][name], self.run_one(**kw), name)

    def test_error_reaches_caller_and_only_input_is_saved(self):
        r = self.run_one(fail_on=2, wait_for_failure=True)
        self.assertEqual(r['error'], 'ConnectionError: save 2 failed')
        self.assertEqual(r['saved_checkpoint_steps'], [-1])

    def test_run_stops_before_issue_refund_once_failure_is_known(self):
        r = self.run_one(fail_on=2, wait_for_failure=True)
        if VERSION == '1.3.2':
            self.assertIn('issue_refund', r['nodes_ran'])   # the bug: work continued
        else:
            self.assertEqual(r['nodes_ran'], ['lookup_order', 'draft_refund'])

    def test_fast_nodes_finish_before_the_failure_is_known(self):
        r = self.run_one(fail_on=2, wait_for_failure=False)
        self.assertEqual(r['nodes_ran'], failed_save.NODES)

    def test_sync_durability_stops_before_any_node(self):
        r = self.run_one(fail_on=2, wait_for_failure=False, durability='sync')
        self.assertEqual(r['nodes_ran'], [])


if __name__ == '__main__':
    unittest.main()
