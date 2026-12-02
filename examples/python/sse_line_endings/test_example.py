"""Expected outcomes for this example. Author: Sandeep Belgavi."""
import json
import unittest

import example
from sse import frame, lines_per_spec


class SseLineEndings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = example.main()

    def test_matches_recorded_output(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(json.loads(json.dumps(self.r)), json.load(f))

    def test_splitlines_breaks_more_than_the_spec_allows(self):
        self.assertEqual(self.r['unicode_breaks_split_by_str_splitlines'],
                         ['U+000A', 'U+000B', 'U+000C', 'U+000D', 'U+001C', 'U+001D', 'U+001E', 'U+0085', 'U+2028', 'U+2029'])

    def test_raw_separators_break_the_splitlines_reader_only(self):
        for label in ('U+2028 line separator', 'U+2029 paragraph separator', 'U+0085 next line'):
            row = self.r[label]
            self.assertTrue(row['break_sent_raw'])
            self.assertTrue(row['splitlines_reader'].startswith('json_error'))
            self.assertEqual((row['spec_reader'], row['splitlines_reader_with_ensure_ascii']), ('ok', 'ok'))

    def test_control_characters_are_escaped_by_json_so_they_never_reach_the_wire(self):
        for label in ('U+000B vertical tab', 'U+001E record separator', 'escaped LF inside JSON'):
            self.assertEqual(self.r[label], {'break_sent_raw': False, 'splitlines_reader': 'ok', 'spec_reader': 'ok',
                                             'splitlines_reader_with_ensure_ascii': 'ok'})

    def test_crlf_cut_between_chunks_is_one_line_end(self):
        self.assertEqual(self.r['crlf_split_across_chunks']['spec_reader_lines'], ['data: {"text": "crlf"}', ''])

    def test_spec_reader_keeps_the_separator_inside_the_value(self):
        body = frame({'t': 'a b'})
        self.assertEqual(list(lines_per_spec([body]))[0], 'data: {"t": "a b"}')


if __name__ == '__main__':
    unittest.main()
