"""An in-memory model of the kubelet's atomic ConfigMap volume layout, and two reloaders.

Author: Sandeep Belgavi. Original teaching code; no cluster and no real symlinks are needed.
The volume holds timestamped directories and a "..data" pointer. An update writes a complete new
directory, then swaps the pointer in one step and removes the old directory, as the kubelet's
AtomicWriter does. Visible names such as refund.yaml always resolve through "..data".

Two reloaders watch the volume:
  * FileIdentityReloader opened refund.yaml once and keeps that file object, like a process
    holding an inode or an inotify watch on the file. It never sees a later version.
  * DataPointerReloader watches "..data". On every change it reads all files of the new version,
    validates them together, and swaps one snapshot only if validation passes.

    python atomic_volume.py      # the scenario as JSON
"""
import hashlib
import json


class AtomicVolume:
    def __init__(self):
        self.dirs = {}            # '..2026_12_13_10_15_04' -> {name: FileObj}
        self.data = None          # name of the current timestamped directory
        self.seq = 0

    def update(self, files):
        self.seq += 1
        new = f'..2026_12_13_10_{15 + self.seq:02d}_04'
        self.dirs[new] = {name: {'content': text} for name, text in files.items()}   # 1. full new dir
        old, self.data = self.data, new                                               # 2. atomic swap
        if old:
            del self.dirs[old]                                                        # 3. remove old dir
        return new

    def open(self, name):
        """Resolve name -> ..data/name and return the file object (its identity)."""
        return self.dirs[self.data][name]

    def read_all(self):
        return {name: f['content'] for name, f in self.dirs[self.data].items()}


def parse(text):
    return dict(line.split(': ', 1) for line in text.strip().splitlines())


def validate(files):
    """The two files must agree: the refund limit may not exceed the approval threshold's cap."""
    refund, limits = parse(files['refund.yaml']), parse(files['limits.yaml'])
    max_refund, cap = int(refund['max_refund']), int(limits['approval_cap'])
    if max_refund > cap:
        raise ValueError(f'max_refund {max_refund} exceeds approval_cap {cap}')
    return {'max_refund': max_refund, 'approval_cap': cap}


def version_hash(files):
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()[:12]


class FileIdentityReloader:
    def __init__(self, volume):
        self.file = volume.open('refund.yaml')

    def poll(self, volume):
        return parse(self.file['content'])['max_refund']


class DataPointerReloader:
    def __init__(self, volume):
        self.seen = volume.data
        self.snapshot = validate(volume.read_all())
        self.version = version_hash(volume.read_all())
        self.failures = 0
        self.events = []

    def poll(self, volume):
        if volume.data == self.seen:
            return
        self.seen = volume.data
        files = volume.read_all()
        try:
            snapshot = validate(files)
        except ValueError as e:
            self.failures += 1                     # keep the old snapshot; count the failure
            self.events.append(f'rejected {version_hash(files)}: {e}')
            return
        self.snapshot, self.version = snapshot, version_hash(files)   # one atomic swap
        self.events.append(f'loaded {self.version}')


VERSIONS = [
    {'refund.yaml': 'max_refund: 1500\n', 'limits.yaml': 'approval_cap: 2000\n'},   # v1
    {'refund.yaml': 'max_refund: 1800\n', 'limits.yaml': 'approval_cap: 2000\n'},   # v2
    {'refund.yaml': 'max_refund: 2500\n', 'limits.yaml': 'approval_cap: 2000\n'},   # v3: files disagree
    {'refund.yaml': 'max_refund: 2500\n', 'limits.yaml': 'approval_cap: 3000\n'},   # v4
]


def run():
    vol = AtomicVolume()
    vol.update(VERSIONS[0])
    by_identity, by_pointer = FileIdentityReloader(vol), DataPointerReloader(vol)
    steps = []
    for i, files in enumerate(VERSIONS[1:], start=2):
        vol.update(files)
        by_pointer.poll(vol)
        steps.append({'version': f'v{i}', 'volume_max_refund': parse(vol.read_all()['refund.yaml'])['max_refund'],
                      'identity_reloader_sees': by_identity.poll(vol),
                      'pointer_reloader_max_refund': by_pointer.snapshot['max_refund'],
                      'pointer_reloader_failures': by_pointer.failures})
    return {'steps': steps, 'pointer_events': by_pointer.events, 'directories_left': list(vol.dirs)}


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
