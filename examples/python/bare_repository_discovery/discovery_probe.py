"""How Git discovers a repository when a clone's .git/HEAD stops being valid.

Author: Sandeep Belgavi. Companion to the aicassindra.com guide on Argo CD 3.6.7 (GHSA-32j2-vqvw-hj3m).

The probe builds, in a temporary directory:
  1. an "upstream" repository whose committed files include HEAD, config, objects/ and refs/ at the top level,
     which is the shape of a bare repository. The committed config is benign: it only sets user.name.
  2. a normal clone of it (the stand-in for an Argo CD repo-server clone).
Then it damages the clone's .git/HEAD, which is the end state the advisory describes after a write through a
symlink into .git, and asks Git which repository it is in and which user.name it sees, with
safe.bareRepository=all (the Git 2.x default) and =explicit (the fix Argo CD applied).

No symlinks are created (Windows needs developer mode for them); the probe reproduces the state after the
overwrite, not the overwrite itself. Requires git on PATH. No network access.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

EMBEDDED_NAME = 'embedded-config-was-read'


def git(cwd: Path, *args: str, bare_policy: str | None = None) -> subprocess.CompletedProcess:
    cmd = ['git']
    if bare_policy:
        cmd += ['-c', f'safe.bareRepository={bare_policy}']
    cmd += list(args)
    env = {**os.environ, 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': os.devnull,
           'GIT_TERMINAL_PROMPT': '0', 'GIT_AUTHOR_NAME': 'probe', 'GIT_AUTHOR_EMAIL': 'probe@example.invalid',
           'GIT_COMMITTER_NAME': 'probe', 'GIT_COMMITTER_EMAIL': 'probe@example.invalid'}
    env.pop('GIT_DIR', None)
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env)


def build(root: Path) -> Path:
    up = root / 'upstream'
    up.mkdir()
    git(up, 'init', '-q', '-b', 'main')
    # Files that look like a bare repository, committed as ordinary content.
    (up / 'HEAD').write_text('ref: refs/heads/main\n')
    (up / 'config').write_text(f'[core]\n\trepositoryformatversion = 0\n\tbare = true\n[user]\n\tname = {EMBEDDED_NAME}\n')
    for d in ('objects/info', 'refs/heads'):
        (up / d).mkdir(parents=True)
        (up / d / '.keep').write_text('')
    (up / 'kustomization.yaml').write_text('resources: []\n')
    git(up, 'add', '-A')
    git(up, 'commit', '-q', '-m', 'fixture: files shaped like a bare repository')
    clone = root / 'clone'
    git(root, 'clone', '-q', str(up), str(clone))
    return clone


def observe(clone: Path, policy: str) -> dict:
    gd = git(clone, 'rev-parse', '--absolute-git-dir', bare_policy=policy)
    name = git(clone, 'config', 'user.name', bare_policy=policy)
    err = (gd.stderr or name.stderr).strip().splitlines()
    return {
        'policy': policy,
        'git_dir': Path(gd.stdout.strip()).name if gd.returncode == 0 else None,
        'is_worktree_root': gd.returncode == 0 and Path(gd.stdout.strip()) == clone.resolve(),
        'user_name': name.stdout.strip() or None,
        'embedded_config_read': name.stdout.strip() == EMBEDDED_NAME,
        'error': re.sub(r"repository '[^']*'", "repository '<clone>'", err[0]) if gd.returncode != 0 and err else None,
    }


def run() -> list[dict]:
    rows = []
    with tempfile.TemporaryDirectory(prefix='bare-probe-') as tmp:
        clone = build(Path(tmp))
        for policy in ('all', 'explicit'):
            rows.append({'state': 'healthy_clone', **observe(clone, policy)})
        # The end state of the attack: the clone's own HEAD no longer names a valid ref.
        (clone / '.git' / 'HEAD').write_text('not a ref\n')
        for policy in ('all', 'explicit'):
            rows.append({'state': 'damaged_head', **observe(clone, policy)})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args()
    rows = run()
    if args.json:
        print(json.dumps(rows, indent=1))
        return
    print(subprocess.run(['git', '--version'], capture_output=True, text=True).stdout.strip())
    for r in rows:
        print(f"{r['state']:<14} {r['policy']:<9} git_dir={r['git_dir']} worktree_is_repo={r['is_worktree_root']} "
              f"embedded_config_read={r['embedded_config_read']} error={r['error']}")


if __name__ == '__main__':
    main()
