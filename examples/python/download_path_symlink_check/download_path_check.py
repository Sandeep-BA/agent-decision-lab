"""Check a local download path against allowed directories, the weak way and the strong way.

Author: Sandeep Belgavi. Companion to "Semantic Kernel Python 1.48.0: A Symlinked File
Name Could Carry a Download Outside the Allowed Folder" on aicassindra.com.

parent_only_check resolves only the directory part and joins the file name back on,
which is the shape Semantic Kernel Python's SessionsPythonTool used before 1.48.0
(pull request 14791). full_path_check resolves the whole path, file name included,
and refuses the allowed directory itself. Both take a resolver so the logic can be
tested with an in-memory link table on any operating system; by default they use
os.path.realpath on the real file system.

safe_open_for_write narrows the remaining window between check and write on POSIX by
refusing to follow a final-component link (O_NOFOLLOW) and refusing to replace an
existing file (O_EXCL). This is an extra hardening step, not part of the 1.48.0 change.
"""
from __future__ import annotations

import ntpath
import os
import posixpath
from typing import Callable, Iterable

Resolver = Callable[[str], str]


def _mod(path: str):
    """posixpath for '/'-style paths (the in-memory tests), ntpath for drive paths."""
    return posixpath if path.startswith("/") else ntpath if os.name == "nt" else posixpath


def _inside(path: str, root: str, join_is_root_ok: bool) -> bool:
    try:
        common = _mod(path).commonpath([root, path])
    except ValueError:  # different drives on Windows
        return False
    if common != root:
        return False
    return join_is_root_ok or path != root


def parent_only_check(local_path: str, allowed: Iterable[str], resolve: Resolver = os.path.realpath) -> tuple[bool, str]:
    m = _mod(local_path)
    parent = m.dirname(local_path) or "."
    checked = m.join(resolve(parent), m.basename(local_path))
    ok = any(_inside(resolve(parent), resolve(a), True) for a in allowed)
    return ok, checked


def full_path_check(local_path: str, allowed: Iterable[str], resolve: Resolver = os.path.realpath) -> tuple[bool, str]:
    checked = resolve(local_path)
    ok = any(_inside(checked, resolve(a), False) for a in allowed)
    return ok, checked


def link_table_resolver(links: dict[str, str]) -> Resolver:
    """A POSIX-style realpath over an in-memory table of symbolic links (absolute targets)."""
    def resolve(path: str) -> str:
        parts = posixpath.normpath(path).split("/")
        out = "/"
        hops = 0
        i = 1
        while i < len(parts):
            out = posixpath.join(out, parts[i])
            if out in links:
                hops += 1
                if hops > 40:
                    raise OSError("too many levels of symbolic links")
                target = links[out]
                rest = parts[i + 1:]
                parts = posixpath.normpath(target).split("/") + rest
                out, i = "/", 1
                continue
            i += 1
        return posixpath.normpath(out)
    return resolve


def safe_open_for_write(path: str) -> int:
    """Create a new file without following a final symlink. POSIX only: Windows has no O_NOFOLLOW."""
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    if not getattr(os, "O_NOFOLLOW", 0):
        raise OSError("O_NOFOLLOW is not available on this platform")
    return os.open(path, flags, 0o600)


def demo() -> list[dict]:
    allowed = ["/srv/bookstore/downloads"]
    links = {
        "/srv/bookstore/downloads/report.csv": "/etc/cron.d/report",          # the file name is a link
        "/srv/bookstore/downloads/archive": "/var/lib/other-tenant",          # a directory in the path is a link
    }
    r = link_table_resolver(links)
    cases = [
        "/srv/bookstore/downloads/CASE-8812.csv",
        "/srv/bookstore/downloads/report.csv",
        "/srv/bookstore/downloads/archive/CASE-8812.csv",
        "/srv/bookstore/downloads/../secrets.txt",
        "/srv/bookstore/downloads",
    ]
    rows = []
    for c in cases:
        old_ok, old_checked = parent_only_check(c, allowed, r)
        new_ok, new_checked = full_path_check(c, allowed, r)
        rows.append({"path": c, "parent_only": "allow" if old_ok else "deny", "parent_only_writes_to": r(c) if old_ok else None,
                     "full_path": "allow" if new_ok else "deny", "resolved": new_checked})
    return rows


if __name__ == "__main__":
    import json
    for row in demo():
        print(json.dumps(row))
