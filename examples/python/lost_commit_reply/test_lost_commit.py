"""Author: Sandeep Belgavi. Skipped unless DATABASE_URL points at a disposable database."""
import os
import unittest


@unittest.skipUnless(os.environ.get('DATABASE_URL'), 'DATABASE_URL is not set')
class LostCommitTest(unittest.TestCase):
    def trial(self, name, mode):
        import lost_commit as m
        return m.trial(getattr(m, name), mode)

    def test_naive_retry_writes_twice_only_when_the_reply_is_lost(self):
        self.assertEqual(self.trial('naive', 'before'), (1, 'ok'))
        self.assertEqual(self.trial('naive', 'reply'), (2, 'ok'))

    def test_request_id_writes_once(self):
        for mode in ('before', 'reply', 'slow'):
            self.assertEqual(self.trial('with_request_id', mode)[0], 1, mode)

    def test_status_writes_once(self):
        for mode in ('before', 'reply', 'slow'):
            self.assertEqual(self.trial('with_status', mode)[0], 1, mode)

    def test_in_progress_is_a_real_answer(self):
        self.assertEqual(self.trial('status_once_then_retry', 'slow')[1], 'first answer: in progress')


if __name__ == '__main__':
    unittest.main()
