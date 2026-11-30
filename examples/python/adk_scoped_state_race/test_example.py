"""Tests for adk_scoped_state_race (offline; no ADK install needed). Author: Sandeep Belgavi."""
import asyncio, json, unittest
from pathlib import Path
import example as ex

HERE = Path(__file__).parent


class T(unittest.TestCase):
    def test_read_merge_write_keeps_one_key(self):
        self.assertEqual(asyncio.run(ex.trial('read_merge_write')), ['user:pref_3'])

    def test_lock_keeps_all(self):
        self.assertEqual(len(asyncio.run(ex.trial('with_lock'))), 4)

    def test_single_statement_keeps_all(self):
        self.assertEqual(len(asyncio.run(ex.trial('single_statement'))), 4)

    def test_merge_patch_null_deletes(self):
        self.assertEqual(ex.merge_patch_null_deletes(), {'user:lang': 'kn'})

    def test_recorded_adk_runs(self):
        r = lambda n: json.loads((HERE / f'recorded_{n}.json').read_text(encoding='utf-8'))
        self.assertEqual(r('parent-245f5d5-mem-0')['trials_all_user_keys_kept'], 0)
        self.assertEqual(r('parent-245f5d5-mem-0')['user_keys_kept_total'], 20)
        self.assertEqual(r('fix-6b2d455-mem-0')['user_keys_kept_total'], 80)
        for n in ('parent-245f5d5-file-0', 'fix-6b2d455-file-0', 'parent-245f5d5-file-0.05', 'fix-6b2d455-file-0.05'):
            self.assertEqual(r(n)['trials_all_user_keys_kept'], 20, n)

    def test_expected_json(self):
        got = ex.summary(); got.pop('sqlite_version')
        want = json.loads((HERE / 'expected.json').read_text(encoding='utf-8')); want.pop('sqlite_version')
        self.assertEqual(got, want)


if __name__ == '__main__':
    unittest.main()
