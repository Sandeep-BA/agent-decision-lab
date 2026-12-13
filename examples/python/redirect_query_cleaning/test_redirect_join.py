r"""Tests against the Location headers recorded from Prometheus 3.16.0 and 3.17.0. Author: Sandeep Belgavi."""
import posixpath
import re
import unittest
from pathlib import Path

import redirect_join as rj

LINE = re.compile(r'^(\S+) prefix=\[(.*?)\] q=\[(.*?)\] -> 302 +\| Location: (.*)$')


def recorded():
    rows = []
    for line in Path(__file__).with_name('recorded_locations.txt').read_text(encoding='utf-8').splitlines():
        m = LINE.match(line.strip())
        if m:
            rows.append(m.groups())
    return rows


class RedirectTests(unittest.TestCase):
    def test_recording_is_complete(self):
        self.assertEqual(len(recorded()), 20)

    def test_models_match_both_releases(self):
        for version, prefix, query, location in recorded():
            fn = rj.vulnerable_location if version == '3.16.0' else rj.fixed_location
            self.assertEqual(fn(prefix, query), location, (version, prefix, query))

    def test_backslash_becomes_another_host_in_a_browser(self):
        req = 'http://127.0.0.1:9090/graph?/../\\evil.example'
        loc = rj.vulnerable_location('', '/../\\evil.example')
        self.assertEqual(loc, '/\\evil.example')
        self.assertTrue(loc.startswith('/'))             # a prefix check would pass it
        self.assertEqual(rj.browser_target(req, loc), 'http://evil.example')
        self.assertFalse(rj.is_safe(req, loc, ''))

    def test_prefix_escape(self):
        req = 'http://127.0.0.1:9090/prom/graph?/../../x'
        self.assertFalse(rj.is_safe(req, rj.vulnerable_location('/prom', '/../../x'), '/prom'))

    def test_fixed_targets_are_all_safe(self):
        self.assertTrue(all(r['fixed_safe'] for r in rj.table()))

    def test_go_clean_rules(self):
        self.assertEqual(rj.go_path_clean('/a//b/./c/..'), '/a/b')
        self.assertEqual(rj.go_path_clean('/../x'), '/x')
        self.assertEqual(rj.go_path_clean('a/../..'), '..')
        self.assertEqual(rj.go_path_clean(''), '.')

    def test_posixpath_is_not_a_drop_in(self):
        self.assertEqual(posixpath.normpath('//evil.example'), '//evil.example')
        self.assertEqual(rj.go_path_clean('//evil.example'), '/evil.example')


if __name__ == '__main__':
    unittest.main()
