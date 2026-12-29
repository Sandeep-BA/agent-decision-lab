"""Turn an IPv4 range into CIDR blocks in four ways. Author: Sandeep Belgavi.

Run: python ranges.py            (tables of the guide)
     python ranges.py --vectors  (test vectors for the lab)
"""
import json
import re
import sys

METHODS = ("exact", "one_cover", "size_at_start", "one_inside")


def parse(text):
    """Dotted decimal with four numbers and no leading zeros; every other spelling is refused."""
    if not re.fullmatch(r"(0|[1-9]\d{0,2})(\.(0|[1-9]\d{0,2})){3}", text):
        raise ValueError(f"not a plain IPv4 address: {text}")
    parts = [int(p) for p in text.split(".")]
    if max(parts) > 255:
        raise ValueError(f"number above 255: {text}")
    return ((parts[0] * 256 + parts[1]) * 256 + parts[2]) * 256 + parts[3]


def show(n):
    return ".".join(str(n >> s & 255) for s in (24, 16, 8, 0))


def size(prefix):
    return 2 ** (32 - prefix)


def exact(start, end):
    """Fewest blocks that contain every address of the range and nothing else."""
    out = []
    while start <= end:
        prefix = 32
        # Grow the block while it still begins at start and ends inside the range.
        while prefix > 0 and start % size(prefix - 1) == 0 and start + size(prefix - 1) - 1 <= end:
            prefix -= 1
        out.append((start, prefix))
        start += size(prefix)
    return out


def one_cover(start, end):
    """The smallest single block that contains the range."""
    prefix = 32
    while start // size(prefix) != end // size(prefix):
        prefix -= 1
    return [(start - start % size(prefix), prefix)]


def size_at_start(start, end):
    """The common mistake: take a prefix that is large enough for the count and write it behind the first address."""
    prefix = 32
    while size(prefix) < end - start + 1:
        prefix -= 1
    return [(start - start % size(prefix), prefix)]


def one_inside(start, end):
    """The largest single block of the exact list; the first one wins a tie."""
    return [max(exact(start, end), key=lambda b: (size(b[1]), -b[0]))]


def convert(first, last, method="exact", last_included=True):
    if method not in METHODS:
        raise ValueError("unknown method")
    start, end = parse(first), parse(last) - (0 if last_included else 1)
    if end < start:
        raise ValueError("the range is empty")
    blocks = {"exact": exact, "one_cover": one_cover, "size_at_start": size_at_start, "one_inside": one_inside}[method](start, end)
    inside = sum(max(0, min(end, b + size(p) - 1) - max(start, b) + 1) for b, p in blocks)
    return {"blocks": [f"{show(b)}/{p}" for b, p in blocks], "wanted": end - start + 1, "covered": sum(size(p) for _, p in blocks),
            "extra": sum(size(p) for _, p in blocks) - inside, "missing": end - start + 1 - inside}


CASES = [("192.0.2.10", "192.0.2.50"), ("192.0.2.0", "192.0.2.255"), ("192.0.2.1", "192.0.2.254"), ("198.51.100.127", "198.51.100.128"), ("10.0.3.0", "10.0.6.255"), ("0.0.0.1", "255.255.255.254")]


def vectors():
    pairs = CASES + [("0.0.0.0", "255.255.255.255"), ("203.0.113.7", "203.0.113.7"), ("172.16.0.0", "172.31.255.255"), ("127.255.255.255", "128.0.0.0"), ("192.0.2.200", "192.0.3.40")]
    out = []
    for first, last in pairs:
        for m in METHODS:
            for inc in (True, False):
                if first == last and not inc:
                    continue
                r = convert(first, last, m, inc)
                out.append([{"first": first, "last": last, "method": m, "lastIncluded": "yes" if inc else "no"}, r["blocks"], r["wanted"], r["extra"], r["missing"]])
    return out


def main():
    for first, last in CASES:
        print(first, "to", last)
        for m in METHODS:
            r = convert(first, last, m)
            text = ", ".join(r["blocks"]) if len(r["blocks"]) <= 8 else f"{len(r['blocks'])} blocks, from {r['blocks'][0]} to {r['blocks'][-1]}"
            print(f"  {m:14}{text}  | wanted {r['wanted']}, extra {r['extra']}, missing {r['missing']}")
    counts = []
    for a in range(256):
        for b in range(a, 256):
            counts.append((a, b, len(exact(a, b)), one_cover(a, b)[0], size_at_start(a, b)[0]))
    n = len(counts)
    print("all", n, "ranges inside one /24")
    print("  one block is exact:", sum(c == 1 for _, _, c, _, _ in counts))
    print("  average blocks:", round(sum(c for _, _, c, _, _ in counts) / n, 2), " most blocks:", max(c for _, _, c, _, _ in counts))
    print("  size at start misses addresses:", sum(b > s + size(p) - 1 for _, b, _, _, (s, p) in counts))
    print("  smallest cover is more than twice the range:", sum(size(p) > 2 * (b - a + 1) for a, b, _, (_, p), _ in counts))


if __name__ == "__main__":
    if "--vectors" in sys.argv:
        print(json.dumps(vectors(), separators=(",", ":")))
    else:
        main()
