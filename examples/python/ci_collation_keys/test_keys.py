"""Expected outcomes on PostgreSQL 18 with ICU. Author: Sandeep Belgavi.

Needs DATABASE_URL pointing at a disposable server; the tests are skipped without one.
Run: python -m unittest -v
"""
import os
import unittest

import psycopg

import keys

URL = os.environ.get("DATABASE_URL")


@unittest.skipUnless(URL, "set DATABASE_URL to a disposable PostgreSQL 16+ server with ICU")
class CollationKeys(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with psycopg.connect(URL, autocommit=True) as conn:
            cls.out = keys.run(conn)

    def test_uniqueness_table(self):
        u = self.out["uniqueness"]
        self.assertEqual(set(u["case"].values()) - {"both kept"}, {"duplicate"})
        self.assertEqual(u["case"]["login_exact"], "both kept")
        self.assertEqual((u["accent"]["login_ci"], u["accent"]["login_ci_ai"]), ("both kept", "duplicate"))
        self.assertEqual((u["composed vs decomposed"]["login_lower"], u["composed vs decomposed"]["login_ci"]), ("both kept", "duplicate"))
        self.assertEqual((u["sharp s"]["login_ci"], u["sharp s"]["login_ci_ai"]), ("both kept", "duplicate"))
        self.assertEqual(set(u["trailing space"].values()), {"both kept"})

    def test_opaque_key_is_merged(self):
        self.assertEqual(self.out["opaque_key_lookup"], "Geetha")

    def test_distinct_keeps_one_spelling(self):
        self.assertEqual(len(self.out["distinct"]), 1)
        self.assertEqual(self.out["group_count"], 3)

    def test_plans(self):
        self.assertIn("login_ci_pkey", self.out["plan_equal"])
        self.assertIn("Seq Scan", self.out["plan_like"])
        self.assertEqual(self.out["found_equal"], "reader77@example.org")

    def test_like_on_18(self):
        if int(self.out["server"].split(".")[0]) >= 18:
            self.assertIs(self.out["like"], True)


if __name__ == "__main__":
    unittest.main()
