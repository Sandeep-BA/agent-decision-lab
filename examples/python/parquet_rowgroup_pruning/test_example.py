"""Author: Sandeep Belgavi. Clustered files are skipped, shuffled files are read in full (200,000-row run for speed)."""
import json
import unittest
from pathlib import Path

import example

R = example.run(200_000)
REC = json.loads((Path(__file__).parent / "expected-1m-pyarrow-26.0.1.json").read_text(encoding="utf-8"))


class RowGroupPruning(unittest.TestCase):
    def test_same_rows_from_both_layouts(self):
        for q in ("narrow_1000_customers", "single_customer"):
            self.assertEqual(R[q]["sorted"]["rows_returned"], R[q]["shuffled"]["rows_returned"], q)

    def test_shuffled_layout_cannot_skip_any_row_group(self):
        for q in ("narrow_1000_customers", "single_customer"):
            self.assertEqual(R[q]["shuffled"]["groups_whose_stats_overlap"], R[q]["shuffled"]["row_groups"], q)
            self.assertLessEqual(R[q]["sorted"]["groups_whose_stats_overlap"], 2, q)

    def test_sorted_layout_reads_far_fewer_bytes(self):
        for q in ("narrow_1000_customers", "single_customer"):
            self.assertLess(R[q]["sorted"]["bytes_read"] * 2, R[q]["shuffled"]["bytes_read"], q)

    def test_recorded_million_row_run(self):
        n = REC["narrow_1000_customers"]
        self.assertEqual((n["sorted"]["bytes_read"], n["shuffled"]["bytes_read"], n["sorted"]["rows_returned"]), (505634, 8002493, 5093))
        self.assertEqual(REC["single_customer"]["sorted"]["bytes_read"], 285654)


if __name__ == "__main__":
    unittest.main()
