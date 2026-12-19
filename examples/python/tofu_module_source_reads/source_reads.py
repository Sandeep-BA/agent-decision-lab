"""Does tofu init let a fetched module read files outside its own package? Author: Sandeep Belgavi.

Builds a throwaway local Git repository that plays the remote module. The file it tries to read is a synthetic note
holding one letter, and the only effect is which local subdirectory gets selected. Nothing is sent anywhere.
"""
import argparse
import os
import re
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path

MAIN = 'module "child" {{\n  source = "./parts/${{{}}}"\n}}\n'


def git(cwd, *args):
    subprocess.run(['git', '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.test',
                    '-c', 'core.autocrlf=false', *args], cwd=cwd, check=True, capture_output=True)


def build(base):
    note = base / 'outside' / 'note.txt'
    note.parent.mkdir()
    note.write_text('b\n')
    remote = base / 'remote'
    for part in 'ab':
        (remote / 'parts' / part).mkdir(parents=True)
        (remote / 'parts' / part / 'main.tf').write_text(f'output "picked" {{\n  value = "{part}"\n}}\n')
    (remote / 'pick.txt').write_text('a\n')
    git(remote, 'init', '-q', '.')
    cases = {
        'file inside the package': 'trimspace(file("${path.module}/pick.txt"))',
        'file outside the package': f'trimspace(file("{note.as_posix()}"))',
        'fileexists outside': f'fileexists("{note.as_posix()}") ? "b" : "a"',
        'fileset inside': 'length(fileset(path.module, "pick.*")) == 1 ? "a" : "b"',
    }
    for n, expr in enumerate(cases.values()):
        (remote / 'main.tf').write_text(MAIN.format(expr))
        git(remote, 'add', '-A')
        git(remote, 'commit', '-qm', f'case {n}')
        git(remote, 'tag', f'case{n}')
    return remote, list(cases)


def init(tofu, base, source, name):
    root = base / name
    root.mkdir()
    (root / 'main.tf').write_text(f'module "m" {{\n  source = "{source}"\n}}\n')
    p = subprocess.run([tofu, 'init', '-no-color'], cwd=root, capture_output=True, text=True, encoding='utf-8')
    text = p.stdout + p.stderr
    if p.returncode == 0:
        return 'selected part ' + re.search(r'm\.child in .*parts[\\/](\w)', text)[1]
    return 'refused: ' + re.search(r'Error: (.*)', text)[1]


def run(tofu):
    base = Path(tempfile.mkdtemp(prefix='tofu-reads-'))
    try:
        remote, names = build(base)
        url = 'git::file://' + ('' if remote.as_posix().startswith('/') else '/') + remote.as_posix()
        rows = [('fetched module, ' + n, init(tofu, base, f'{url}?ref=case{i}', f'root{i}')) for i, n in enumerate(names)]
        git(remote, 'checkout', '-q', 'case1')
        rows.append(('local path module, file outside', init(tofu, base, '../remote', 'rootlocal')))
        return rows
    finally:
        def writable(fn, path, _):
            os.chmod(path, stat.S_IWRITE)
            fn(path)
        shutil.rmtree(base, onerror=writable)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('tofu', nargs='+', help='path to one or more tofu binaries')
    for binary in a.parse_args().tofu:
        binary = os.path.abspath(binary)
        print(subprocess.run([binary, 'version'], capture_output=True, text=True).stdout.splitlines()[0])
        for name, result in run(binary):
            print(f'  {name:42}{result}')


if __name__ == '__main__':
    main()
