"""Run release_inputs.sh against throwaway local repositories. Author: Sandeep Belgavi.
Needs git and bash on PATH. Run: python -m unittest -v test_example.py"""
import os, shutil, subprocess, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENV = dict(os.environ, GIT_AUTHOR_NAME='Example', GIT_AUTHOR_EMAIL='example@example.invalid',
           GIT_COMMITTER_NAME='Example', GIT_COMMITTER_EMAIL='example@example.invalid', GIT_CONFIG_NOSYSTEM='1')


def git(cwd, *a):
    return subprocess.run(['git', '-c', 'core.autocrlf=false', *a], cwd=cwd, env=ENV, check=True, capture_output=True, text=True).stdout.strip()


@unittest.skipUnless(shutil.which('git') and shutil.which('bash'), 'needs git and bash')
class T(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        git(self.tmp, 'init', '-q', '--bare', '-b', 'main', 'origin.git')
        w = self.tmp / 'w'; git(self.tmp, 'init', '-q', '-b', 'main', str(w))
        git(w, 'remote', 'add', 'origin', '../origin.git')
        git(w, 'commit', '-q', '--allow-empty', '-m', 'base'); git(w, 'push', '-q', 'origin', 'main')
        self.tips = {}
        for b in ('agent/CASE-1042-reply', 'agent/CASE-1043-reply'):
            git(w, 'switch', '-q', '-c', b, 'main')
            (w / (b.split('/')[1] + '.txt')).write_text(b + '\n', encoding='utf-8', newline=chr(10))
            git(w, 'add', '.'); git(w, 'commit', '-q', '-m', b); git(w, 'push', '-q', 'origin', b)
            self.tips[b] = git(w, 'rev-parse', 'HEAD')
        self.w = w
        self.rel = self.tmp / 'rel'; git(self.tmp, 'clone', '-q', 'origin.git', str(self.rel))
        (self.rel / 'approved-branches.txt').write_text('agent/CASE-1042-reply\nagent/CASE-1043-reply\n', encoding='utf-8', newline=chr(10))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_records_each_tip_and_merges_by_id(self):
        subprocess.run(['bash', str(HERE / 'release_inputs.sh')], cwd=self.rel, env=ENV, check=True, capture_output=True)
        recorded = dict(l.split() for l in (self.rel / 'release-inputs.txt').read_text(encoding='utf-8').splitlines())
        self.assertEqual(recorded, self.tips)
        log = git(self.rel, 'log', '--format=%s', '-2')
        self.assertIn('Merge agent/CASE-1043-reply at ' + self.tips['agent/CASE-1043-reply'], log)

    def test_branch_moving_after_recording_does_not_change_release(self):
        # Record first, then a push lands on one branch before the merge step.
        sh = (HERE / 'release_inputs.sh').read_text(encoding='utf-8')
        record, rest = sh.split('# Fetch the recorded commits by id', 1)
        (self.rel / 'record.sh').write_text(record, encoding='utf-8', newline=chr(10))
        (self.rel / 'merge.sh').write_text('set -euo pipefail\n# Fetch the recorded commits by id' + rest, encoding='utf-8', newline=chr(10))
        subprocess.run(['bash', 'record.sh'], cwd=self.rel, env=ENV, check=True, capture_output=True)
        git(self.w, 'switch', '-q', 'agent/CASE-1042-reply')
        (self.w / 'late.txt').write_text('late\n', encoding='utf-8'); git(self.w, 'add', '.'); git(self.w, 'commit', '-q', '-m', 'late change')
        git(self.w, 'push', '-q', 'origin', 'agent/CASE-1042-reply')
        subprocess.run(['bash', 'merge.sh'], cwd=self.rel, env=ENV, check=True, capture_output=True)
        self.assertFalse((self.rel / 'late.txt').exists())


if __name__ == '__main__':
    unittest.main()
