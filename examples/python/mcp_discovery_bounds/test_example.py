"""Tests for the bounded discovery pager. Author: Sandeep Belgavi."""
import json
import subprocess
import sys
import unittest
from pathlib import Path
import bounded as B


class BoundedTest(unittest.TestCase):
    def kind(self, fetch, **kw):
        with self.assertRaises(B.DiscoveryLimit) as c:
            B.list_all(fetch, **kw)
        return c.exception

    def test_endless_cursor_stops_after_the_page_limit(self):
        e = self.kind(B.fake_server('endless'))
        self.assertEqual((e.kind, e.pages, e.items), ('pages', 100, 1000))

    def test_item_limit_is_inclusive_and_checked_per_page(self):
        self.assertEqual(len(B.list_all(B.fake_server('finite', 1000, 1))), 1000)
        self.assertEqual(self.kind(B.fake_server('finite', 1001, 1)).kind, 'items')

    def test_exactly_the_page_limit_is_allowed(self):
        self.assertEqual(len(B.list_all(B.fake_server('finite', 1, 100))), 100)
        self.assertEqual(self.kind(B.fake_server('finite', 1, 101)).kind, 'pages')

    def test_a_repeated_cursor_is_caught_before_the_page_limit(self):
        e = self.kind(B.fake_server('loop'))
        self.assertEqual((e.kind, e.pages), ('cursor_repeat', 4))

    def test_page_bytes_are_bounded_before_parsing(self):
        self.assertEqual(self.kind(B.fake_server('huge', 1, 1, 2_000_000)).kind, 'page_bytes')

    def test_wall_clock_limit_uses_the_injected_clock(self):
        ticks = iter(range(0, 1000, 10))
        e = self.kind(B.fake_server('endless'), max_pages=None, max_items=None, max_seconds=35, clock=lambda: next(ticks))
        self.assertEqual((e.kind, e.pages), ('time', 4))

    def test_none_disables_a_limit(self):
        self.assertEqual(len(B.list_all(B.fake_server('finite', 1, 150), max_pages=None)), 150)

    def test_expected_output(self):
        out = subprocess.run([sys.executable, 'example.py'], capture_output=True, text=True, cwd=Path(__file__).parent, check=True).stdout
        self.assertEqual(json.loads(out), json.loads(Path(__file__).with_name('expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
