"""Tests for the atomic volume model and the two reloaders. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import atomic_volume as av


class AtomicVolumeTests(unittest.TestCase):
    def test_recorded_output(self):
        recorded = json.loads(Path(__file__).with_name('expected_output.json').read_text(encoding='utf-8'))
        self.assertEqual(recorded, av.run())

    def test_identity_reloader_never_sees_a_later_version(self):
        self.assertEqual({s['identity_reloader_sees'] for s in av.run()['steps']}, {'1500'})

    def test_pointer_reloader_sees_every_version(self):
        self.assertEqual(len(av.run()['pointer_events']), 3)

    def test_disagreeing_files_are_rejected_and_old_snapshot_kept(self):
        v3 = av.run()['steps'][1]
        self.assertEqual((v3['pointer_reloader_max_refund'], v3['pointer_reloader_failures']), (1800, 1))

    def test_reader_never_sees_a_mix(self):
        vol = av.AtomicVolume()
        vol.update(av.VERSIONS[2])
        before = vol.read_all()
        vol.update(av.VERSIONS[3])
        after = vol.read_all()
        self.assertIn(before, av.VERSIONS)
        self.assertIn(after, av.VERSIONS)

    def test_only_the_current_directory_remains(self):
        self.assertEqual(len(av.run()['directories_left']), 1)


if __name__ == '__main__':
    unittest.main()
