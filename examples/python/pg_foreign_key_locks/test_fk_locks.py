"""Author: Sandeep Belgavi. Skipped unless DATABASE_URL points at a disposable database."""
import os
import unittest


@unittest.skipUnless(os.environ.get('DATABASE_URL'), 'DATABASE_URL is not set')
class ForeignKeyLockTest(unittest.TestCase):
    def test_matrix(self):
        import fk_locks as f
        got = {name: (a, b) for name, a, b in f.matrix()}
        for name in ('update status', 'update id to the same value', 'select for key share', 'select for share', 'select for no key update'):
            self.assertEqual(got[name], (False, False), name)
        for name in ('update unique code to a new value', 'update id to a new value', 'delete', 'select for update'):
            self.assertEqual(got[name], (True, True), name)

    def test_for_update_after_child_insert_deadlocks(self):
        import fk_locks as f
        self.assertEqual(f.two_writers('select 1 from fk_lab.orders where id = 1 for update'), ['committed', 'deadlock'])
        self.assertEqual(f.two_writers('select 1 from fk_lab.orders where id = 1 for no key update'), ['committed', 'committed'])


if __name__ == '__main__':
    unittest.main()
