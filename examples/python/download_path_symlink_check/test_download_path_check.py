"""Tests for the download path checks. Author: Sandeep Belgavi."""
import json
import os
import tempfile
import unittest
from pathlib import Path

import download_path_check as d

ALLOWED = ["/srv/bookstore/downloads"]
LINKS = {"/srv/bookstore/downloads/report.csv": "/etc/cron.d/report",
         "/srv/bookstore/downloads/archive": "/var/lib/other-tenant"}


class LinkTableTests(unittest.TestCase):
    def setUp(self):
        self.r = d.link_table_resolver(LINKS)

    def test_recorded_demo(self):
        expected = json.loads(Path(__file__).with_name("expected_output.json").read_text(encoding="utf-8"))
        self.assertEqual(d.demo(), expected)

    def test_only_the_linked_file_name_separates_the_checks(self):
        differ = [row["path"] for row in d.demo() if row["parent_only"] != row["full_path"]]
        self.assertEqual(differ, ["/srv/bookstore/downloads/report.csv"])

    def test_parent_only_writes_through_the_link(self):
        ok, checked = d.parent_only_check("/srv/bookstore/downloads/report.csv", ALLOWED, self.r)
        self.assertTrue(ok)
        self.assertEqual(checked, "/srv/bookstore/downloads/report.csv")    # what was checked
        self.assertEqual(self.r("/srv/bookstore/downloads/report.csv"), "/etc/cron.d/report")   # where bytes go

    def test_prefix_is_not_containment(self):
        ok, _ = d.full_path_check("/srv/bookstore/downloads-old/x.csv", ALLOWED, self.r)
        self.assertFalse(ok)

    def test_link_that_stays_inside_is_allowed(self):
        r = d.link_table_resolver({"/srv/bookstore/downloads/latest.csv": "/srv/bookstore/downloads/CASE-8812.csv"})
        ok, checked = d.full_path_check("/srv/bookstore/downloads/latest.csv", ALLOWED, r)
        self.assertTrue(ok)
        self.assertEqual(checked, "/srv/bookstore/downloads/CASE-8812.csv")

    def test_link_loop_is_an_error(self):
        r = d.link_table_resolver({"/a/x": "/a/y", "/a/y": "/a/x"})
        with self.assertRaises(OSError):
            r("/a/x")


class RealFileSystemTests(unittest.TestCase):
    """Runs where symbolic links can be created (Linux, macOS, Windows with developer mode)."""

    def test_real_symlink_to_outside_is_denied(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            allowed, outside = root / "allowed", root / "outside"
            allowed.mkdir()
            outside.mkdir()
            link = allowed / "report.csv"
            try:
                link.symlink_to(outside / "report.csv")
            except (OSError, NotImplementedError):
                self.skipTest("symbolic links cannot be created here")
            self.assertTrue(d.parent_only_check(str(link), [str(allowed)])[0])
            self.assertFalse(d.full_path_check(str(link), [str(allowed)])[0])

    def test_safe_open_refuses_existing_and_linked_targets(self):
        if not getattr(os, "O_NOFOLLOW", 0):
            self.skipTest("O_NOFOLLOW is POSIX only")
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "new.csv"
            os.close(d.safe_open_for_write(str(target)))
            with self.assertRaises(FileExistsError):
                d.safe_open_for_write(str(target))
            link = Path(tmp) / "link.csv"
            link.symlink_to(Path(tmp) / "elsewhere.csv")
            with self.assertRaises(OSError):
                d.safe_open_for_write(str(link))


if __name__ == "__main__":
    unittest.main()
