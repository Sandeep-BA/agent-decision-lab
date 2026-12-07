"""A content-addressed cache with verify-on-write, and an audit. Author: Sandeep Belgavi.

Models the flaw fixed in Helm 4.3.3: a shared cache that stores downloads under
the digest a repository claims. With verify_on_write=False, one repository can
plant bytes under another repository's digest. This is not Helm code.
"""
import hashlib
from pathlib import Path


class DigestMismatch(ValueError):
    pass


def sha256(data):
    return hashlib.sha256(data).hexdigest()


class ContentCache:
    def __init__(self, root, verify_on_write=True):
        self.root, self.verify_on_write = Path(root), verify_on_write
        self.root.mkdir(parents=True, exist_ok=True)

    def get(self, digest):
        p = self.root / digest
        return p.read_bytes() if p.exists() else None

    def put(self, claimed_digest, data):
        actual = sha256(data)
        if self.verify_on_write:
            if claimed_digest and claimed_digest != actual:
                raise DigestMismatch(f"downloaded content digest mismatched: expected {claimed_digest}, got {actual}")
            key = actual
        else:
            key = claimed_digest
        (self.root / key).write_bytes(data)
        return key


class Repository:
    """An index of chart name -> claimed digest, and a store of chart bytes."""

    def __init__(self, name, charts, claims=None):
        self.name, self.charts = name, dict(charts)
        self.index = {chart: sha256(data) for chart, data in self.charts.items()}
        self.index.update(claims or {})
        self.downloads = 0

    def download(self, chart):
        self.downloads += 1
        return self.charts[chart]


def fetch(cache, repo, chart):
    """Use the cache when the claimed digest is present, otherwise download and cache."""
    digest = repo.index[chart]
    cached = cache.get(digest)
    if cached is not None:
        return cached
    data = repo.download(chart)
    cache.put(digest, data)
    return data


def audit(cache):
    """Keys whose content does not hash to the key: entries planted before verification."""
    return sorted(p.name for p in cache.root.iterdir() if p.is_file() and sha256(p.read_bytes()) != p.name)
