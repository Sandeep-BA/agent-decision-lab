"""Weaviate alias repoint authorization and a guarded cutover, modelled offline.

Author: Sandeep Belgavi. Synthetic. `can_repoint` restates the check order in Weaviate 1.41.1's
UpdateAlias (pull request 13995 and its follow-up): update_aliases on the new target, then on the
collection the alias currently points to. Denials name the requested target only, so a caller cannot
learn the current target. The pre-fix server is modelled as checking the new target only. Role patterns
use shell-style wildcards. No Weaviate server is contacted.
"""
from __future__ import annotations

from fnmatch import fnmatch


def can_repoint(role: dict, alias: str, current: str, new: str) -> tuple[bool, str]:
    def allowed(collection: str) -> bool:
        return any(fnmatch(collection, p) for p in role["update_aliases"])
    if not allowed(new):
        return False, f"403: no update_aliases on {new}"
    if role.get("server") == "1.41.1" and not allowed(current):
        return False, f"403: no update_aliases on {new}"
    return True, "ok"


def contains_fix(version: str) -> bool:
    """Releases that contain the merge commit, by tag ancestry checked on 2026-12-08."""
    major, minor, patch = (int(x) for x in version.split("."))
    if (major, minor) == (1, 41):
        return patch >= 1
    if (major, minor) == (1, 40):
        return patch >= 9
    return (major, minor) > (1, 41)


def cutover(aliases: dict, collections: dict, role: dict, alias: str, new: str,
            expected_count: int, probes: dict, audit: list, tolerance: float = 0.01) -> dict:
    """Move `alias` to `new` only if the role may, the collection is complete and probes answer."""
    current = aliases[alias]
    ok, why = can_repoint(role, alias, current, new)
    if not ok:
        audit.append({"alias": alias, "from": current, "to": new, "result": why})
        return {"moved": False, "reason": why}
    target = collections.get(new)
    if target is None:
        why = f"collection {new} does not exist"
    elif abs(target["count"] - expected_count) > expected_count * tolerance:
        why = f"{new} holds {target['count']} objects, expected {expected_count}"
    else:
        bad = [q for q, want in probes.items() if target["answers"].get(q) != want]
        why = f"probe queries failed: {bad}" if bad else ""
    if why:
        audit.append({"alias": alias, "from": current, "to": new, "result": "refused: " + why})
        return {"moved": False, "reason": why}
    aliases[alias] = new
    audit.append({"alias": alias, "from": current, "to": new, "result": "moved"})
    return {"moved": True, "reason": "ok", "rollback_to": current}
