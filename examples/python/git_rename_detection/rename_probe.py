"""Measure when Git sees a rename, and when history, blame and merges lose a file.

Author: Sandeep Belgavi. Companion to "Git Does Not Record Renames: When log --follow,
blame and Merges Lose a File, and How to Keep Its History" on aicassindra.com.

Git stores snapshots. A rename is inferred later by comparing a deleted path with an
added path; it counts when the similarity index reaches a threshold (50% by default).
This script builds throw-away repositories in a temporary directory and records:

1. rename plus edit in one commit, at increasing edit sizes: the similarity Git reports,
   and whether `git log --follow` reaches the original commit, with the default
   threshold and with -M30%;
2. the same edit split into a rename-only commit and an edit commit;
3. `git blame` on a function moved into a new file, with and without -C;
4. a merge where one branch renames and edits a file and the other edits the old path;
5. the rename limit: inexact renames skipped when there are more candidates than -l.

Synthetic content for Belgavi's Book Store. Needs only git on PATH. Usage:
    python rename_probe.py [--out recorded_run.json]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ENV_BASE = {
    "GIT_AUTHOR_NAME": "Sandeep Belgavi", "GIT_AUTHOR_EMAIL": "author@example.invalid",
    "GIT_COMMITTER_NAME": "Sandeep Belgavi", "GIT_COMMITTER_EMAIL": "author@example.invalid",
    "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
}


def policy_source(variant: str = "a", lines: int = 20) -> list[str]:
    """Twenty distinct lines of a returns-policy module."""
    return [f"RULE_{i:02d}_{variant} = 'returns rule {i} for CASE-{4100 + i}, version {variant}'\n" for i in range(lines)]


class Repo:
    def __init__(self, root: Path):
        self.root = root
        self.tick = 0
        root.mkdir(parents=True)
        self.git("init", "-q", "-b", "main")
        self.git("config", "core.autocrlf", "false")

    def git(self, *args: str, check: bool = True) -> str:
        env = dict(os.environ, **ENV_BASE)
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = f"2026-12-14T10:{self.tick // 60:02d}:{self.tick % 60:02d}+05:30"
        r = subprocess.run(["git", *args], cwd=self.root, env=env, capture_output=True, text=True, encoding="utf-8")
        if check and r.returncode != 0:
            raise RuntimeError(f"git {' '.join(args)} failed: {r.stderr.strip()}")
        return r.stdout + (r.stderr if not check else "")

    def write(self, rel: str, lines: list[str]) -> None:
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("".join(lines), encoding="utf-8", newline="\n")

    def commit(self, msg: str) -> str:
        self.tick += 1
        self.git("add", "-A")
        self.git("commit", "-q", "-m", msg)
        return self.git("rev-parse", "--short", "HEAD").strip()


def follow_subjects(repo: Repo, path: str, *extra: str) -> list[str]:
    out = repo.git("log", "--follow", *extra, "--format=%s", "--", path)
    return [s for s in out.splitlines() if s]


def rename_status(repo: Repo, *extra: str) -> str:
    out = repo.git("show", "--format=", "--name-status", *extra, "HEAD")
    return " ".join(out.split())


def scenario_one_commit(tmp: Path, changed: int) -> dict:
    r = Repo(tmp / f"one_commit_{changed}")
    lines = policy_source()
    r.write("returns_policy.py", lines)
    r.commit("add returns policy")
    edited = [policy_source("b")[i] if i < changed else lines[i] for i in range(len(lines))]
    (r.root / "returns_policy.py").unlink()
    r.write("policies/returns.py", edited)
    r.commit("move and rewrite returns policy")
    return {
        "lines_changed_of_20": changed,
        "status_default": rename_status(r),
        "status_M30": rename_status(r, "-M30%"),
        "follow_default_reaches_origin": "add returns policy" in follow_subjects(r, "policies/returns.py"),
        "follow_M30_reaches_origin": "add returns policy" in follow_subjects(r, "policies/returns.py", "-M30%"),
    }


def scenario_two_commits(tmp: Path, changed: int) -> dict:
    r = Repo(tmp / f"two_commits_{changed}")
    lines = policy_source()
    r.write("returns_policy.py", lines)
    r.commit("add returns policy")
    r.git("mv", "returns_policy.py", "policies_returns.py")
    r.commit("rename only")
    edited = [policy_source("b")[i] if i < changed else lines[i] for i in range(len(lines))]
    r.write("policies_returns.py", edited)
    r.commit("rewrite returns policy")
    return {
        "lines_changed_of_20": changed,
        "follow_default_reaches_origin": "add returns policy" in follow_subjects(r, "policies_returns.py"),
        "subjects": follow_subjects(r, "policies_returns.py"),
    }


def scenario_blame(tmp: Path) -> dict:
    r = Repo(tmp / "blame")
    helper = [f"def refund_line_{i}(order):\n    return order.total * {i} // 100  # CASE-52{i:02d} refund share\n" for i in range(6)]
    other = [f"def shipping_note_{i}():\n    return 'ship note {i}'\n" for i in range(4)]
    r.write("orders.py", other + helper)
    r.commit("add order helpers")
    r.write("orders.py", other + ["# refunds moved to refunds.py\n"])
    r.write("refunds.py", ["# refund helpers\n"] + helper)
    r.commit("move refund helpers to refunds.py")
    total = sum(1 for _ in (r.root / "refunds.py").read_text(encoding="utf-8").splitlines())

    def attributed(*extra: str) -> int:
        out = r.git("blame", "--line-porcelain", *extra, "refunds.py")
        return sum(1 for ln in out.splitlines() if ln == "summary add order helpers")
    return {"lines_in_new_file": total, "blamed_on_original_commit_plain": attributed(),
            "blamed_on_original_commit_C": attributed("-C")}


def scenario_merge(tmp: Path, changed: int) -> dict:
    r = Repo(tmp / f"merge_{changed}")
    lines = policy_source()
    r.write("returns_policy.py", lines)
    r.commit("add returns policy")
    r.git("checkout", "-q", "-b", "move")
    edited = [policy_source("b")[i] if i < changed else lines[i] for i in range(len(lines))]
    (r.root / "returns_policy.py").unlink()
    r.write("policies/returns.py", edited)
    r.commit("move returns policy")
    r.git("checkout", "-q", "main")
    fix = list(lines)
    fix[19] = "RULE_19_a = 'returns rule 19 for CASE-4119, window 30 days'\n"
    r.write("returns_policy.py", fix)
    r.commit("fix rule 19 window")
    r.tick += 1
    out = r.git("merge", "--no-edit", "-s", "ort", "move", check=False)
    conflicted = "CONFLICT" in out
    new_path = r.root / "policies" / "returns.py"
    fix_landed = new_path.exists() and "window 30 days" in new_path.read_text(encoding="utf-8")
    conflict_line = next((ln.strip() for ln in out.splitlines() if "CONFLICT" in ln), "")
    return {"lines_changed_of_20_on_move_branch": changed, "conflict": conflicted, "conflict_message": conflict_line,
            "fix_landed_in_new_path": fix_landed}


def scenario_rename_limit(tmp: Path, keep_basename: bool) -> dict:
    """Four files moved with a one-line edit each; inspect with the default limit and with -l2."""
    r = Repo(tmp / f"limit_{keep_basename}")
    for k in range(4):
        r.write(f"old/policy_{k}.py", policy_source(f"p{k}"))
    r.commit("add four policies")
    for k in range(4):
        src = policy_source(f"p{k}")
        src[0] = f"# moved and touched {k}\n"
        (r.root / f"old/policy_{k}.py").unlink()
        r.write(f"new/policy_{k}.py" if keep_basename else f"new/rules_{k}_moved.py", src)
    r.commit("move four policies with a one-line edit each")
    full = r.git("show", "--format=", "--name-status", "HEAD")
    limited = r.git("show", "--format=", "--name-status", "-l2", "HEAD", check=False)
    return {"basename_kept": keep_basename,
            "renames_found_default": sum(1 for ln in full.splitlines() if ln.startswith("R")),
            "renames_found_l2": sum(1 for ln in limited.splitlines() if ln.startswith("R")),
            "warning_l2": next((ln.strip() for ln in limited.splitlines() if "warning" in ln.lower()), "")}


def run() -> dict:
    with tempfile.TemporaryDirectory(prefix="rename_probe_") as d:
        tmp = Path(d)
        return {
            "git": subprocess.run(["git", "--version"], capture_output=True, text=True).stdout.strip(),
            "one_commit": [scenario_one_commit(tmp, c) for c in (0, 4, 8, 10, 12, 16)],
            "two_commits": [scenario_two_commits(tmp, c) for c in (16,)],
            "blame": scenario_blame(tmp),
            "merge": [scenario_merge(tmp, c) for c in (4, 12)],
            "rename_limit": [scenario_rename_limit(tmp, False), scenario_rename_limit(tmp, True)],
        }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    result = run()
    text = json.dumps(result, indent=1)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    sys.stdout.write(text + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
