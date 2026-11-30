"""Tests for username canonical keys. Author: Sandeep Belgavi."""
import json, subprocess, sys, unittest, unicodedata
from pathlib import Path
import usernames as u

HERE = Path(__file__).resolve().parent


class UsernameTests(unittest.TestCase):
    def test_example_output_matches_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))

    def test_case_width_and_composition_share_one_key(self):
        self.assertEqual(u.username_key('Jenya'), u.username_key('jenya'))
        self.assertEqual(u.username_key('Geetha'), u.username_key('Ｇｅｅｔｈａ'))
        self.assertEqual(u.username_key('José'), u.username_key('José'))

    def test_compatibility_characters_are_rejected_not_mapped(self):
        for s in ('ﬁona', 'Åsa'):
            with self.assertRaises(ValueError):
                u.username_key(s)

    def test_spaces_and_invisible_characters_are_rejected(self):
        for s in ('tanishka ', 'hansi​ni', 'a b', ''):
            with self.assertRaises(ValueError, msg=ascii(s)):
                u.username_key(s)

    def test_confusables_are_not_merged_by_normalization(self):
        self.assertNotEqual(u.username_key('dinky'), u.username_key('dіnky'))

    def test_lower_keeps_sharp_s_but_casefold_merges_it(self):
        self.assertNotEqual(u.username_key('strasse'), u.username_key('straße'))
        self.assertEqual('straße'.casefold(), 'strasse')

    def test_key_is_idempotent(self):
        for _, a, b in u.PAIRS:
            for s in (a, b):
                try:
                    k = u.username_key(s)
                except ValueError:
                    continue
                self.assertEqual(u.username_key(k), k)
                self.assertTrue(unicodedata.is_normalized('NFC', k))

    def test_unique_index_blocks_lookalike_registrations(self):
        out = dict(u.register(['Jenya', 'JENYA', 'Jenｙa']))
        self.assertEqual(list(out.values()), ['registered', 'duplicate of an existing account', 'duplicate of an existing account'])


if __name__ == '__main__':
    unittest.main()
