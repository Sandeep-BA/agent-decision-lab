"""Skill discovery through the turn's filesystem permissions, with an access-keyed cache.
Author: Sandeep Belgavi.

An original model of the problem fixed in openai/codex PR 59291, written in Python; it is not
Codex code. Skills are folders that contain a SKILL.md. A turn grants read access to some
roots. Three discovery implementations are compared:

- unrestricted:  walks the filesystem directly, ignoring the turn's grants
- restricted:    walks through an accessor built from the grants, but caches by (turn, roots)
- access_keyed:  walks through the accessor and adds the grants' fingerprint to the cache key

The scenario creates a synthetic workspace in a temporary directory: an allowed project
folder and a denied folder holding an unreviewed skill.
"""
import hashlib, json, os, tempfile
from pathlib import Path


class Accessor:
    """Read-only view limited to granted roots. Anything else raises PermissionError."""

    def __init__(self, granted):
        self.granted = sorted(str(Path(g).resolve()) for g in granted)

    def allowed(self, path):
        p = str(Path(path).resolve())
        return any(p == g or p.startswith(g + os.sep) for g in self.granted)

    def listdir(self, path):
        if not self.allowed(path):
            raise PermissionError(path)
        return sorted(os.listdir(path))

    def cache_key(self):
        return hashlib.sha256('\n'.join(self.granted).encode()).hexdigest()[:12]


def walk_unrestricted(roots):
    found = []
    for root in roots:
        for d in sorted(Path(root).iterdir()):
            if (d / 'SKILL.md').is_file():
                found.append(d.name)
    return found


def walk_restricted(roots, fs):
    found = []
    for root in roots:
        try:
            names = fs.listdir(root)
        except PermissionError:
            continue  # a root the turn cannot read contributes no skills
        for n in names:
            d = Path(root) / n
            try:
                if 'SKILL.md' in fs.listdir(d):
                    found.append(n)
            except (PermissionError, NotADirectoryError):
                continue
    return found


class Discovery:
    def __init__(self, mode):
        if mode not in ('unrestricted', 'restricted', 'access_keyed'):
            raise ValueError(mode)
        self.mode, self.cache, self.walks = mode, {}, 0

    def skills(self, turn, roots, fs):
        key = (turn, tuple(roots)) + ((fs.cache_key(),) if self.mode == 'access_keyed' else ())
        if key in self.cache:
            return self.cache[key], 'cache'
        self.walks += 1
        found = walk_unrestricted(roots) if self.mode == 'unrestricted' else walk_restricted(roots, fs)
        self.cache[key] = found
        return found, 'walk'


def workspace():
    base = Path(tempfile.mkdtemp())
    for folder, skill in [('project/skills', 'refund-letter'), ('project/skills', 'order-lookup'),
                          ('downloads/skills', 'unreviewed-bulk-export')]:
        d = base / folder / skill
        d.mkdir(parents=True)
        (d / 'SKILL.md').write_text(f'# {skill}\nSynthetic skill for the example.\n', encoding='utf-8')
    return base


def scenario():
    base = workspace()
    roots = [str(base / 'project/skills'), str(base / 'downloads/skills')]
    both = Accessor([base / 'project', base / 'downloads'])
    project_only = Accessor([base / 'project'])
    steps = [('turn-1', '1 turn grants project and downloads', both), ('turn-1', '2 user revokes downloads mid-turn', project_only),
             ('turn-1', '3 user restores downloads', both), ('turn-2', '4 new turn granted project only', project_only)]
    out = {}
    for mode in ('unrestricted', 'restricted', 'access_keyed'):
        d = Discovery(mode)
        out[mode] = []
        for turn, label, fs in steps:
            found, how = d.skills(turn, roots, fs)
            out[mode].append({'step': label, 'skills': found, 'source': how,
                              'leaks_denied_skill': 'unreviewed-bulk-export' in found and fs is project_only})
    return out


if __name__ == '__main__':
    print(json.dumps(scenario(), indent=1))
