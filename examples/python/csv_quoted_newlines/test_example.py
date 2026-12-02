"""Expected outcomes for this example. Author: Sandeep Belgavi."""
import json
import unittest

import example
from csvsplit import record_boundaries


class QuotedNewlines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = example.main()

    def test_matches_recorded_output(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(json.loads(json.dumps(self.r)), json.load(f))

    def test_line_count_is_not_record_count(self):
        self.assertEqual((self.r['records'], self.r['records_with_multiline_note'], self.r['physical_lines_like_wc_l']), (20000, 589, 20785))

    def test_line_splits_pass_or_fail_by_luck(self):
        s = self.r['split_by_lines']
        self.assertEqual(s['5000']['malformed_or_misaligned'], 0)
        self.assertEqual((s['250']['rows'], s['250']['malformed_or_misaligned']), (20004, 4))
        self.assertEqual(s['100']['malformed_or_misaligned'], 22)
        self.assertEqual(s['250']['first_bad_row'], ['Leave with the front desk."'])

    def test_resync_at_lf_breaks_more_as_workers_grow(self):
        b = self.r['byte_ranges_resync_at_next_lf']
        self.assertEqual([b[w]['malformed_or_misaligned'] for w in ('4', '16', '64')], [0, 1, 4])

    def test_record_boundaries_keep_every_record(self):
        for w, v in self.r['byte_ranges_at_record_boundaries'].items():
            self.assertEqual(v, {'rows': 20000, 'malformed_or_misaligned': 0}, w)

    def test_newline_empty_keeps_embedded_crlf(self):
        self.assertEqual(self.r['csv_reader_newline_empty']['notes_keeping_crlf'], 195)
        self.assertEqual(self.r['csv_reader_newline_default']['notes_keeping_crlf'], 0)

    def test_doubled_quotes_keep_parity(self):
        data = b'a,"say ""hi""\nthere"\r\nb,c\r\n'
        self.assertEqual(record_boundaries(data), [len(b'a,"say ""hi""\nthere"\r\n'), len(data)])


if __name__ == '__main__':
    unittest.main()
