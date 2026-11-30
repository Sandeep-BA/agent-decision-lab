"""Tests for digest-gated response chaining. Author: Sandeep Belgavi. Standard library only."""
import json
import unittest
from pathlib import Path

import chain

HERE = Path(__file__).resolve().parent


class Chaining(unittest.TestCase):
    def test_always_chain_keeps_redacted_text_in_front_of_the_model(self):
        r = chain.scenario('always_chain')
        self.assertEqual(r['requests_after_redaction_that_still_saw_the_card'], 2)
        self.assertEqual(r['messages_uploaded'], [1, 1, 1, 1])

    def test_digest_chains_only_while_history_is_unchanged(self):
        r = chain.scenario('digest')
        self.assertEqual([s['mode'] for s in r['steps']], ['full history', 'chained', 'full history', 'full history'])
        self.assertEqual(r['requests_after_redaction_that_still_saw_the_card'], 0)

    def test_digest_after_compaction_sends_the_summary(self):
        last = chain.scenario('digest')['steps'][-1]['model_saw']
        self.assertEqual(last[0], 'Summary of 4 earlier messages.')

    def test_never_chain_is_correct_but_uploads_more(self):
        self.assertEqual(chain.scenario('never_chain')['messages_uploaded'], [1, 3, 5, 4])

    def test_digest_ignores_key_order(self):
        self.assertEqual(chain.digest([{'role': 'user', 'content': 'a'}]), chain.digest([{'content': 'a', 'role': 'user'}]))

    def test_example_output_is_pinned(self):
        self.assertEqual(chain.build(), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
