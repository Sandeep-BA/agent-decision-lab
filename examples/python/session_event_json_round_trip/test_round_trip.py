"""Tests for the session event round trip. Author: Sandeep Belgavi.

The comparison tests run offline. The database test runs when PGHOST is set and a server answers.
"""
import json
import os
import unittest
from pathlib import Path

import round_trip as r


class ComparisonTests(unittest.TestCase):
    def test_integer_route_read_back_as_float_differs(self):
        self.assertFalse(r.strict_equal(json.loads('{"route": [3]}'), json.loads('{"route": [3.0]}')))

    def test_empty_null_and_missing_differ(self):
        a, b, c = json.loads('{"route": []}'), json.loads('{"route": null}'), json.loads("{}")
        self.assertFalse(r.strict_equal(a, b))
        self.assertFalse(r.strict_equal(b, c))
        self.assertFalse(r.strict_equal(a, c))

    def test_negative_zero_is_kept_distinct(self):
        self.assertFalse(r.strict_equal(-0.0, 0.0))

    def test_whitespace_only_change_is_text_only(self):
        self.assertEqual(r.differences('{"a": 1}', '{"a":1}'), ["text changed"])

    def test_all_fixtures_are_valid_json(self):
        for doc in r.FIXTURES.values():
            json.loads(doc)


@unittest.skipUnless(os.environ.get("PGHOST"), "set PGHOST (and PGPORT, PGUSER, PGDATABASE) to run against PostgreSQL")
class DatabaseTest(unittest.TestCase):
    def test_matches_recording(self):
        import psycopg
        with psycopg.connect(autocommit=True) as conn:
            got = r.run(conn)
        expected = json.loads(Path(__file__).with_name("recorded_run.json").read_text(encoding="utf-8"))
        for name in r.FIXTURES:
            self.assertEqual(got["fixtures"][name]["json"], ["unchanged"], name)
            self.assertEqual(got["fixtures"][name]["jsonb"], expected["fixtures"][name]["jsonb"], name)
        self.assertEqual(got["distinctions"], expected["distinctions"])
        self.assertTrue(got["generated_index_copy"]["restored_text_unchanged"])


if __name__ == "__main__":
    unittest.main()
