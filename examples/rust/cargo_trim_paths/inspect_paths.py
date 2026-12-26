"""Find build-machine paths in a binary, or show where two builds differ. Author: Sandeep Belgavi.

Usage: python inspect_paths.py scan BINARY NEEDLE     count occurrences of NEEDLE (for example your home directory)
       python inspect_paths.py diff A B               number of differing bytes and which PE header fields they are in
"""
import re
import struct
import sys
from collections import Counter
from pathlib import Path


def scan(data, needle):
    """Every printable run that contains the needle, with either slash and any case, in UTF-8 or UTF-16."""
    n = needle.lower().replace("\\", "/")
    hits = Counter()
    for text in (data.decode("latin-1"), data[::2].decode("latin-1") if b"\0" in data else ""):
        for m in re.finditer(r"[\x20-\x7e]{4,}", text):
            s = m[0]
            low = s.lower().replace("\\", "/")
            at = low.find(n)
            while at >= 0:
                hits[re.match(r"[A-Za-z0-9_.:/\\~ -]*", s[at:])[0].strip()] += 1
                at = low.find(n, at + 1)
    return hits


def pe_fields(data):
    if data[:2] != b"MZ":
        return {}
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    return {"TimeDateStamp": range(pe + 8, pe + 12), "CheckSum": range(pe + 24 + 64, pe + 24 + 68)}


def diff(a, b):
    if len(a) != len(b):
        return None, {"length": abs(len(a) - len(b))}
    where = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
    fields, named = pe_fields(a), Counter()
    for i in where:
        named[next((f for f, r in fields.items() if i in r), "elsewhere")] += 1
    return len(where), dict(named)


if __name__ == "__main__":
    mode, first, second = sys.argv[1:4]
    if mode == "scan":
        found = scan(Path(first).read_bytes(), second)
        print(sum(found.values()), "occurrences")
        for s, c in found.most_common(10):
            print(f"{c:4} {s}")
        sys.exit(1 if found else 0)
    print(*diff(Path(first).read_bytes(), Path(second).read_bytes()))
