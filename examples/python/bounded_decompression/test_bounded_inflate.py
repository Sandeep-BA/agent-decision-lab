"""Tests for the bounded request-body decoder. Author: Sandeep Belgavi."""
import gzip
import json
import unittest
import zlib
from pathlib import Path

import bounded_inflate as b

LIMIT = 1024 * 1024


class BoundedInflateTests(unittest.TestCase):
    def test_recorded_decisions(self):
        recorded = json.loads(Path(__file__).with_name("recorded_run.json").read_text(encoding="utf-8"))
        rows = {r["fixture"]: r for r in recorded["rows"]}
        for name, (body, enc) in b.fixtures().items():
            self.assertEqual(len(body), rows[name]["compressed_bytes"], name)
            self.assertEqual(b.measure(b.bounded, body, enc, LIMIT)[0], rows[name]["bounded"], name)
            self.assertEqual(b.measure(b.per_member, body, LIMIT)[0], rows[name]["per_member_cap"], name)

    def test_exactly_at_limit_is_accepted_and_one_over_is_rejected(self):
        body = gzip.compress(b"a" * 1000, mtime=0)
        self.assertEqual(len(b.bounded(body, "gzip", 1000)), 1000)
        with self.assertRaises(b.TooLarge):
            b.bounded(body, "gzip", 999)

    def test_budget_is_shared_across_members(self):
        member = gzip.compress(b"x" * 600, mtime=0)
        self.assertEqual(len(b.per_member(member * 3, 1000)), 1800)   # the bug: each member fits
        with self.assertRaises(b.TooLarge):
            b.bounded(member * 3, "gzip", 1000)                        # the fix: one budget
        self.assertEqual(len(b.bounded(member * 3, "gzip", 1800)), 1800)

    def test_negative_limit_is_refused_because_zero_max_length_means_unlimited(self):
        with self.assertRaises(ValueError):
            b.bounded(gzip.compress(b"x"), "gzip", -1)
        d = zlib.decompressobj()
        self.assertEqual(len(d.decompress(zlib.compress(b"y" * 5000), 0)), 5000)   # documented zlib behaviour

    def test_zlib_and_raw_deflate(self):
        data = b"CASE-6120 " * 100
        self.assertEqual(b.bounded(zlib.compress(data), "deflate", LIMIT), data)
        raw = zlib.compressobj(wbits=-zlib.MAX_WBITS)
        self.assertEqual(b.bounded(raw.compress(data) + raw.flush(), "deflate", LIMIT), data)

    def test_truncated_and_unknown_encodings_are_bad_requests(self):
        body = gzip.compress(b"z" * 10000, mtime=0)
        with self.assertRaises(b.BadBody):
            b.bounded(body[:-12], "gzip", LIMIT)
        with self.assertRaises(b.BadBody):
            b.bounded(body, "br", LIMIT)

    def test_identity_body_is_limited_too(self):
        self.assertEqual(b.bounded(b"abc", "identity", 3), b"abc")
        with self.assertRaises(b.TooLarge):
            b.bounded(b"abcd", "", 3)


if __name__ == "__main__":
    unittest.main()
