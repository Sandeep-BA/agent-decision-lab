"""Does a patch change the function that its header names? Author: Sandeep Belgavi.

`misplaced` compares a file before and after a patch and names every changed line whose enclosing header is
not one of the headers that the patch asked for. It does not depend on the library that applied the patch.
"""
from __future__ import annotations

import difflib
import importlib.metadata
import random
import sysconfig
import time
from pathlib import Path

SOURCE = '''def approve():
    status = "open"
    return status


def audit():
    note = "none"
    return note


def reject():
    status = "open"
    return status


class Refund:
    def approve():
        pass


def approve():
    status = "open"
    return status
'''

PATCH = '''@@ def audit():
-    note = "none"
+    note = "checked"
     return note
@@ def approve():
-    status = "open"
+    status = "approved"
     return status
'''


def headers(patch: str) -> list[str]:
    return [line[3:].strip() for line in patch.splitlines() if line.startswith("@@ ")]


def enclosing(lines: list[str], i: int) -> str:
    """Nearest line above `i` that is a def or class with smaller indentation than line `i`."""
    indent = len(lines[i]) - len(lines[i].lstrip())
    for j in range(i, -1, -1):
        text = lines[j]
        if text.strip() and len(text) - len(text.lstrip()) < indent and text.lstrip().startswith(("def ", "class ", "async def ")):
            return text.strip()
    return ""


def misplaced(before: str, after: str, patch: str) -> list[tuple[int, str]]:
    """(line number, enclosing header) for each changed line outside the headers named in the patch."""
    a, b, wanted = before.splitlines(), after.splitlines(), set(headers(patch))
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        at = enclosing(b, j1) if j1 < j2 else enclosing(a, i1)
        if at not in wanted:
            out.append((j1 + 1, at))
    return out


def functions(lines: list[str]):
    """(header index, index of a one-line change target) for top-level style functions with a short body."""
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith("def ") and s.endswith(":") and i + 2 < len(lines):
            indent = len(line) - len(line.lstrip())
            body = lines[i + 1:i + 3]
            if all(x.strip() and len(x) - len(x.lstrip()) > indent and not x.strip().startswith(('"', "'", "#", "@", "def ")) for x in body):
                yield i, i + 1


def parent_class(lines: list[str], h: int) -> str:
    """The class line directly around the def at index h, or an empty string."""
    above = enclosing(lines, h)
    return above if above.startswith("class ") else ""


def study(apply_diff, files: int, seed: int = 22, with_class: bool = False) -> dict:
    """Two-hunk patches from the standard library in which the second header also occurs above the first hunk.

    Patches are split by the first header: `unique` if it does not occur earlier in the file, `repeated` if it does.
    With `with_class`, a method's hunk starts with two header lines, the class and then the def.
    """
    rng = random.Random(seed)
    root = Path(sysconfig.get_paths()["stdlib"])
    paths = sorted(p for p in root.rglob("*.py") if "site-packages" not in p.parts and "test" not in p.parts)
    rng.shuffle(paths)
    out = {k: dict(patches=0, right=0, wrong=0, wrong_found_by_check=0, refused=0) for k in ("unique", "repeated")}
    for p in paths[:files]:
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        found = list(functions(lines))
        first_at: dict[str, int] = {}
        for k, line in enumerate(lines):
            first_at.setdefault(line.strip(), k)
        for (h1, t1), (h2, t2) in zip(found, found[1:]):
            if first_at[lines[h2].strip()] >= h1:
                continue
            counts = out["repeated" if first_at[lines[h1].strip()] < h1 else "unique"]
            patch, want = [], list(lines)
            for h, t in ((h1, t1), (h2, t2)):
                if with_class and parent_class(lines, h):
                    patch.append("@@ " + parent_class(lines, h))
                patch += ["@@ " + lines[h].strip(), "-" + lines[t], "+" + lines[t] + "  # edited", " " + lines[t + 1]]
                want[t] = lines[t] + "  # edited"
            before, text = "\n".join(lines) + "\n", "\n".join(patch) + "\n"
            counts["patches"] += 1
            try:
                got = apply_diff(before, text)
            except ValueError:
                counts["refused"] += 1
                continue
            if got.splitlines() == want:
                counts["right"] += 1
            else:
                counts["wrong"] += 1
                counts["wrong_found_by_check"] += bool(misplaced(before, got, text))
    return out


if __name__ == "__main__":
    from agents.apply_diff import apply_diff

    print("openai-agents", importlib.metadata.version("openai-agents"))
    try:
        after = apply_diff(SOURCE, PATCH)
        for n, (x, y) in enumerate(zip(SOURCE.splitlines(), after.splitlines()), 1):
            if x != y:
                print(f"line {n}: {x.strip()!r} -> {y.strip()!r} inside {enclosing(after.splitlines(), n - 1)!r}")
        print("misplaced", misplaced(SOURCE, after, PATCH))
    except ValueError as e:
        print("ValueError:", e)
    start = time.perf_counter()
    for with_class in (False, True):
        print("class line added" if with_class else "def line only", study(apply_diff, 700, with_class=with_class))
    print(f"{time.perf_counter() - start:.0f} s")
