"""Shorten PostgreSQL identifiers without losing the difference. Author: Sandeep Belgavi."""
import hashlib
from collections import defaultdict

LIMIT = 63


def server_name(name, limit=LIMIT):
    """What PostgreSQL keeps: the first 63 bytes, cut at a character boundary (UTF-8 database)."""
    return name.encode()[:limit].decode(errors="ignore")


def short_name(name, limit=LIMIT):
    """Return the name, or a shorter one that ends in a hash of the full name."""
    raw = name.encode()
    if len(raw) <= limit:
        return name
    tag = "_" + hashlib.sha256(raw).hexdigest()[:8]
    return raw[: limit - len(tag)].decode(errors="ignore") + tag


def collisions(names, limit=LIMIT):
    """Group different names that the server would store as one."""
    groups = defaultdict(set)
    for n in names:
        groups[server_name(n, limit)].add(n)
    return {k: sorted(v) for k, v in groups.items() if len(v) > 1}


def main():
    base = "ix_customer_support_case_history_customer_id_opened_at_status_priority"
    names = [base, base + "_channel", "ix_case_owner"]
    for n in names:
        print(len(n.encode()), server_name(n) == n, short_name(n))
    for kept, group in collisions(names).items():
        print("collision:", kept, "<-", len(group), "names")
    print("after shortening:", collisions([short_name(n) for n in names]) or "no collision")


if __name__ == "__main__":
    main()
