"""Tests for the range companion. Author: Sandeep Belgavi."""
import ipaddress
import json
import random
import unittest
from pathlib import Path

import ranges as r


class RangeTest(unittest.TestCase):
    def library(self, first, last):
        return [str(n) for n in ipaddress.summarize_address_range(ipaddress.ip_address(first), ipaddress.ip_address(last))]

    def test_exact_equals_the_standard_library(self):
        rnd = random.Random(7)
        pairs = list(r.CASES)
        for _ in range(2000):
            a, b = sorted(rnd.randrange(2**32) for _ in range(2))
            pairs.append((r.show(a), r.show(b)))
        for first, last in pairs:
            self.assertEqual(r.convert(first, last)["blocks"], self.library(first, last))

    def test_one_cover_is_wide_at_a_boundary(self):
        got = r.convert("198.51.100.127", "198.51.100.128", "one_cover")
        self.assertEqual((got["blocks"], got["extra"]), (["198.51.100.0/24"], 254))

    def test_size_at_start_misses_the_end(self):
        got = r.convert("10.0.3.0", "10.0.6.255", "size_at_start")
        self.assertEqual((got["blocks"], got["extra"], got["missing"]), (["10.0.0.0/22"], 768, 768))

    def test_host_bits_are_refused_by_the_library(self):
        self.assertRaises(ValueError, ipaddress.ip_network, "192.0.2.10/26")
        self.assertEqual(str(ipaddress.ip_network("192.0.2.10/26", strict=False)), "192.0.2.0/26")

    def test_ends(self):
        self.assertEqual(r.convert("192.0.2.0", "192.0.3.0", last_included=False)["blocks"], ["192.0.2.0/24"])
        self.assertEqual(r.convert("192.0.2.0", "192.0.3.0")["blocks"], ["192.0.2.0/24", "192.0.3.0/32"])
        self.assertEqual(len(r.convert("0.0.0.1", "255.255.255.254")["blocks"]), 62)

    def test_ipv6_with_the_library(self):
        self.assertEqual(self.library("2001:db8::", "2001:db8::ffff"), ["2001:db8::/112"])
        self.assertEqual(len(self.library("2001:db8::1", "2001:db8::fffe")), 30)

    def test_vectors_and_invalid_input(self):
        self.assertEqual(json.loads((Path(__file__).parent / "vectors.json").read_text(encoding="utf-8")), r.vectors())
        for bad in (("192.0.2.010", "192.0.2.20"), ("192.0.2.300", "192.0.2.20"), ("192.0.2", "192.0.2.20"), ("192.0.2.20", "192.0.2.10")):
            self.assertRaises(ValueError, r.convert, *bad)


if __name__ == "__main__":
    unittest.main()
