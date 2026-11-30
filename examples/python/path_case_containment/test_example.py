"""Tests for path containment and fail-closed ignore filtering. Author: Sandeep Belgavi."""
import json, subprocess, sys, unittest
from pathlib import Path
import containment as c

HERE = Path(__file__).resolve().parent
ROOT = c.ROOT


class ContainmentTests(unittest.TestCase):
    def test_example_output_matches_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))

    def test_case_sensitive_check_rejects_editor_casing(self):
        self.assertFalse(c.contains_case_sensitive('c:\\users\\geetha\\shop\\.env', ROOT))
        self.assertTrue(c.contains_lowercased('c:\\users\\geetha\\shop\\.env', ROOT))
        self.assertTrue(c.contains_pure_windows('c:\\users\\geetha\\shop\\.env', ROOT))

    def test_fail_open_filter_processes_an_ignored_file(self):
        self.assertEqual(c.decide('c:\\users\\geetha\\shop\\.env', ROOT, c.RULES, 'case_sensitive', 'fail_open'), 'process')

    def test_fail_closed_filter_never_processes_what_it_cannot_place(self):
        for label, path in c.PATHS:
            for check in ('case_sensitive', 'lowercased', 'pure_windows'):
                d = c.decide(path, ROOT, c.RULES, check, 'fail_closed')
                if not c.CHECKS[check](path, ROOT):
                    self.assertEqual(d, 'refuse (outside workspace)', (label, check))

    def test_prefix_without_separator_is_wrong(self):
        self.assertTrue(c.contains_prefix_only('C:\\Users\\Geetha\\shop-old\\server.pem', ROOT))
        self.assertFalse(c.contains_lowercased('C:\\Users\\Geetha\\shop-old\\server.pem', ROOT))

    def test_dot_dot_is_normalized_before_the_check(self):
        for check in c.CHECKS:
            self.assertFalse(c.CHECKS[check]('c:\\users\\geetha\\shop\\..\\notes\\todo.txt', ROOT), check)

    def test_root_itself_and_drive_root(self):
        self.assertTrue(c.contains_lowercased('c:\\USERS\\geetha\\SHOP', ROOT))
        self.assertTrue(c.contains_lowercased('D:\\data\\x', 'd:\\'))


if __name__ == '__main__':
    unittest.main()
