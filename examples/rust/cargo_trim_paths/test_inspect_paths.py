"""Tests for inspect_paths.py on small synthetic byte strings. Author: Sandeep Belgavi."""
import struct
import unittest

import inspect_paths as p


def fake_pe(stamp, checksum, body=b"same"):
    data = bytearray(0x200)
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, 0x80)
    struct.pack_into("<I", data, 0x88, stamp)
    struct.pack_into("<I", data, 0x80 + 24 + 64, checksum)
    return bytes(data) + body


class InspectTest(unittest.TestCase):
    def test_finds_either_slash_and_any_case(self):
        data = b"\0\1D:\\Work\\app\\src\\main.rs\0d:/work/app\0nothing\0"
        self.assertEqual(sum(p.scan(data, "D:\\work").values()), 2)

    def test_finds_utf16(self):
        self.assertEqual(sum(p.scan("D:\\work\\app".encode("utf-16-le"), "D:/work").values()), 1)

    def test_clean_data(self):
        self.assertFalse(p.scan(b"\0/cargo/build-dir/app\0", "D:/work"))

    def test_diff_names_the_header_fields(self):
        self.assertEqual(p.diff(fake_pe(1, 5), fake_pe(2, 6)), (2, {"TimeDateStamp": 1, "CheckSum": 1}))
        self.assertEqual(p.diff(fake_pe(1, 5, b"same"), fake_pe(1, 5, b"sale")), (1, {"elsewhere": 1}))


if __name__ == "__main__":
    unittest.main()
