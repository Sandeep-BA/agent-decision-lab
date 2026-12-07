"""Assert which operator class serves which query shape. Author: Sandeep Belgavi.

Uses the recorded plans by default. Set OPCLASS_DSN (with psycopg installed) to run the same assertions against a live PostgreSQL 18 server.
"""
import os, unittest
from opclass_check import QUERIES, check_live, indexes_used, summarize
from demo import RECORDED

EXPECTED = {
    "containment status": (True, True, False),
    "containment array element": (True, True, False),
    "jsonpath exists": (True, True, False),
    "jsonpath predicate": (True, True, False),
    "key exists": (True, False, False),
    "text extraction equality": (False, False, True),
}


class OpclassTests(unittest.TestCase):
    def assert_expected(self, summary):
        self.assertEqual(set(summary), set(QUERIES))
        for label, (ops, path, btree) in EXPECTED.items():
            got = summary[label]
            self.assertEqual((got["jsonb_ops"], got["jsonb_path_ops"], got["expression_btree"]), (ops, path, btree), label)

    def test_recorded(self):
        self.assert_expected(summarize(RECORDED["result"]))

    def test_plan_walker(self):
        plan = [{"Plan": {"Node Type": "Aggregate", "Plans": [{"Node Type": "Bitmap Heap Scan", "Plans": [{"Node Type": "Bitmap Index Scan", "Index Name": "x"}]}]}}]
        self.assertEqual(indexes_used(plan), ["x"])

    @unittest.skipUnless(os.environ.get("OPCLASS_DSN"), "set OPCLASS_DSN to test a live server")
    def test_live(self):
        self.assert_expected(summarize(check_live(os.environ["OPCLASS_DSN"])))


if __name__ == "__main__":
    unittest.main()
