# bare_repository_discovery

**Author: Sandeep Belgavi**

Companion to the guide *Argo CD 3.6.7: Symlinks Into .git Turned a Clone Into a Bare Repository, and safe.bareRepository Stops It* on aicassindra.com
(https://aicassindra.com/blogs/security/argo_cd_3_6_7_symlink_git_dir_bare_repository.html).

`discovery_probe.py` builds an upstream repository whose committed files look like a bare repository (HEAD, config, objects/, refs/; the config only sets a benign user.name), clones it, then damages the clone's .git/HEAD, the end state the advisory describes. It asks git which repository it is in and whether it read the committed config, with safe.bareRepository set to all and to explicit on the command line.

Files: discovery_probe.py, test_discovery_probe.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13 on Windows 11. git on PATH (recorded with git 2.46.0.windows.1). No network. No symlinks are created; the probe writes the damaged HEAD directly.

## Run

```
python discovery_probe.py
python discovery_probe.py --json
python -m unittest -v
```

## Expected output

```
git version 2.46.0.windows.1
healthy_clone  all       git_dir=.git worktree_is_repo=False embedded_config_read=False error=None
healthy_clone  explicit  git_dir=.git worktree_is_repo=False embedded_config_read=False error=None
damaged_head   all       git_dir=clone worktree_is_repo=True embedded_config_read=True error=None
damaged_head   explicit  git_dir=None worktree_is_repo=False embedded_config_read=False error=fatal: cannot use bare repository '<clone>' (safe.bareRepository is 'explicit')
```

## Tests

Three tests: a healthy clone uses .git under both settings, a damaged HEAD makes git treat the worktree as the repository and read the committed config under all, and explicit refuses it.

## Limitations

- The committed config is deliberately harmless; the probe shows that git reads it, not what a hostile config could do.
- It reproduces the state after the write through a symlink, not Argo CD's Kustomize, Helm or hydrator code paths.
- Setting safe.bareRepository on the command line counts as protected configuration; a repository-local setting does not.
