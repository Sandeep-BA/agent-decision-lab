"""Author: Sandeep Belgavi. Set TOFU_OLD (1.13.11 or 1.12.13) and TOFU_NEW (1.13.12 or 1.12.14) to run."""
import os
import unittest
import source_reads as s


class SourceReadTest(unittest.TestCase):
    @unittest.skipUnless(os.environ.get('TOFU_OLD'), 'TOFU_OLD is not set')
    def test_old_version_reads_outside_the_package(self):
        r = dict(s.run(os.environ['TOFU_OLD']))
        self.assertEqual(r['fetched module, file outside the package'], 'selected part b')
        self.assertEqual(r['fetched module, fileexists outside'], 'selected part b')

    @unittest.skipUnless(os.environ.get('TOFU_NEW'), 'TOFU_NEW is not set')
    def test_new_version_refuses(self):
        r = dict(s.run(os.environ['TOFU_NEW']))
        self.assertEqual(r['fetched module, file inside the package'], 'selected part a')
        for k in ('file outside the package', 'fileexists outside', 'fileset inside'):
            self.assertTrue(r['fetched module, ' + k].startswith('refused'), k)
        self.assertEqual(r['local path module, file outside'], 'selected part b')


if __name__ == '__main__':
    unittest.main()
