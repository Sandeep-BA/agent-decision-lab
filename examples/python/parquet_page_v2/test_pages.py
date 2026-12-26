"""Check the two recorded runs, and the page inspector when pyarrow is installed. Author: Sandeep Belgavi."""
import json
import tempfile
import unittest
from pathlib import Path

import pages

HERE = Path(__file__).resolve().parent


class PagesTest(unittest.TestCase):
    def setUp(self):
        self.old, self.new = (json.loads((HERE / f"measured_{v}.json").read_text(encoding="utf-8"))["files"] for v in ("26.0.0", "27.0.0"))

    def test_only_the_default_changed(self):
        for c in ("snappy", "zstd", "none"):
            self.assertEqual((self.old[c + " default"]["pages"], self.new[c + " default"]["pages"]), (["DATA_PAGE"], ["DATA_PAGE_V2"]))
            for v in ("v1", "v2"):
                self.assertEqual(self.old[f"{c} {v}"]["size"], self.new[f"{c} {v}"]["size"])

    def test_format_version_does_not_show_the_page_version(self):
        self.assertEqual({f["format_version"] for d in (self.old, self.new) for f in d.values()}, {"2.6"})

    def test_every_file_reads_back(self):
        self.assertTrue(all(f["reads_back_equal"] for d in (self.old, self.new) for f in d.values()))

    def test_header_parser(self):
        self.assertEqual([pages.page_type(bytes(b), 0) for b in ([0x15, 0], [0x15, 4], [0x15, 6])], ["DATA_PAGE", "DICTIONARY_PAGE", "DATA_PAGE_V2"])
        with self.assertRaises(ValueError):
            pages.page_type(b"\x00\x00", 0)

    def test_inspector_on_a_new_file(self):
        try:
            import pyarrow.parquet as pq
        except ImportError:
            self.skipTest("pyarrow is not installed")
        with tempfile.TemporaryDirectory() as d:
            for version, kind in (("1.0", "DATA_PAGE"), ("2.0", "DATA_PAGE_V2")):
                path = str(Path(d) / "t.parquet")
                pq.write_table(pages.table(500), path, data_page_version=version)
                self.assertEqual(set(pages.first_page_types(path).values()), {kind})


if __name__ == "__main__":
    unittest.main()
