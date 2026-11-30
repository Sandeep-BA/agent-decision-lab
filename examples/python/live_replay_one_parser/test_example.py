"""Tests for the one-parser rule. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import example as ex

EXPECTED = json.loads((Path(__file__).resolve().parent / 'expected.json').read_text(encoding='utf-8'))


class OneParserTest(unittest.TestCase):
    def test_expected_matrix(self):
        self.assertEqual(ex.matrix(), EXPECTED)

    def test_only_old_shape_with_old_parser_fails(self):
        failing = {(r['reply'], r['stored_as'], r['replay_parser']) for r in EXPECTED if r['result'] != 'same as live'}
        self.assertEqual(failing, {('fenced', 'message_only', 'parse_without_fence'),
                                   ('fenced-no-lang', 'message_only', 'parse_without_fence')})

    def test_shared_parser_round_trips_every_reply(self):
        for name, reply in ex.REPLIES.items():
            for shape in ('message_only', 'parsed'):
                self.assertEqual(ex.resume(ex.live_step(reply, shape)), ex.parse_schema_reply(reply), (name, shape))

    def test_strip_fence_edges(self):
        self.assertEqual(ex.strip_fence('{"a": 1}'), '{"a": 1}')
        self.assertEqual(ex.strip_fence('```json {"a":1}```'), '{"a":1}')
        self.assertEqual(ex.strip_fence('```'), '```')            # too short to be a fence pair
        self.assertEqual(ex.strip_fence('```json\n' + ' ' * 50000), '```json\n' + ' ' * 50000)  # unclosed: returned as is, fast

    def test_schema_still_enforced(self):
        with self.assertRaises(ValueError):
            ex.parse_schema_reply('```json\n{"title": 3}\n```')


if __name__ == '__main__':
    unittest.main()
