"""Author: Sandeep Belgavi"""
import random
import unittest
import watch_model as w


class WatchTest(unittest.TestCase):
    def test_short_outage_replays_the_delete(self):
        for mode in ('merge', 'replace'):
            c = w.missed_delete(mode, 5)
            self.assertEqual((c.relists, c.ghosts()), (1, []))
            self.assertIn(('DELETED', 'worker-b'), c.handled)

    def test_merge_after_410_keeps_a_ghost(self):
        c = w.missed_delete('merge', 6)
        self.assertEqual((c.relists, c.ghosts()), (2, ['worker-b']))

    def test_replace_after_410_synthesises_the_delete(self):
        c = w.missed_delete('replace', 6)
        self.assertEqual((c.relists, c.ghosts()), (2, []))
        self.assertIn(('DELETED (from diff)', 'worker-b'), c.handled)

    def test_bookmarks_avoid_relists_for_a_quiet_selector(self):
        self.assertGreater(w.quiet_selector(False).relists, 1)
        self.assertEqual(w.quiet_selector(True).relists, 1)

    def test_replace_converges_under_random_changes(self):
        rng = random.Random(4)
        s = w.Server(6)
        c = w.Client(s, bookmarks=True)
        for _ in range(3000):
            n = f'o{rng.randrange(8)}'
            if n in s.objects and rng.random() < .4:
                s.delete(n)
            else:
                s.put(n, team='desk', build=str(rng.random()))
            if rng.random() < .15:
                c.sync()
                self.assertEqual(c.cache, s.list()[1])
        self.assertGreater(c.relists, 10)

    def test_a_create_and_delete_inside_the_gap_is_never_seen(self):
        s = w.Server(2)
        c = w.Client(s)
        c.sync()
        s.put('brief', team='desk')
        s.delete('brief')
        s.put('x', team='desk')
        s.put('y', team='desk')
        c.sync()
        self.assertNotIn('brief', [n for _, n in c.handled])


if __name__ == '__main__':
    unittest.main()
