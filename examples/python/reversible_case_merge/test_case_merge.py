"""Author: Sandeep Belgavi"""
import unittest
import case_merge as m


class MergeTest(unittest.TestCase):
    def setUp(self):
        self.db = m.seed()

    def merge(self, a, s, **k):
        seen = dict(self.db.execute('select id, version from cases'))
        return m.propose_merge(self.db, a, s, seen, 'test', **k)

    def refused(self, code, fn, *a, **k):
        with self.assertRaises(m.MergeRefused) as e:
            fn(*a, **k)
        self.assertEqual(str(e.exception), code)

    def test_refusals_have_stable_codes_and_write_nothing(self):
        self.refused('DIFFERENT_CUSTOMER', self.merge, 'CASE-204', 'CASE-201')
        self.refused('UNKNOWN_CASE', self.merge, 'CASE-999', 'CASE-201')
        self.refused('STALE_READ', m.propose_merge, self.db, 'CASE-202', 'CASE-201', {'CASE-201': 0, 'CASE-202': 1}, 'x')
        self.assertEqual(self.db.execute('select count(*) from redirects').fetchone()[0], 0)

    def test_cycle_and_double_merge_are_refused(self):
        self.merge('CASE-202', 'CASE-201')
        self.refused('WOULD_CYCLE', self.merge, 'CASE-201', 'CASE-202')
        self.refused('ALREADY_MERGED', self.merge, 'CASE-202', 'CASE-203')

    def test_undo_returns_every_note_to_the_id_it_was_written_to(self):
        before = {c: m.view(self.db, c)['notes'] for c in ('CASE-201', 'CASE-202')}
        self.merge('CASE-202', 'CASE-201')
        m.add_note(self.db, 'CASE-202', 'late reply')
        self.assertEqual(len(m.view(self.db, 'CASE-201')['notes']), 3)
        m.undo_merge(self.db, 'CASE-202')
        self.assertEqual(m.view(self.db, 'CASE-201')['notes'], before['CASE-201'])
        self.assertEqual(m.view(self.db, 'CASE-202')['notes'], before['CASE-202'] + [('CASE-202', 'late reply')])

    def test_undo_twice_is_refused(self):
        self.merge('CASE-202', 'CASE-201')
        m.undo_merge(self.db, 'CASE-202')
        self.refused('NOT_MERGED', m.undo_merge, self.db, 'CASE-202')

    def test_rewriting_children_cannot_be_undone(self):
        m.destructive_merge(self.db, 'CASE-202', 'CASE-201')
        self.assertEqual(m.view(self.db, 'CASE-202')['notes'], [])
        self.assertEqual({c for c, _ in m.view(self.db, 'CASE-201')['notes']}, {'CASE-201'})

    def test_flattened_redirects_undo_the_wrong_group(self):
        def build(flat):
            db = m.seed()
            seen = lambda: dict(db.execute('select id, version from cases'))
            m.propose_merge(db, 'CASE-203', 'CASE-202', seen(), 'x')
            m.propose_merge(db, 'CASE-202', 'CASE-201', seen(), 'x')
            if flat:
                m.flatten(db)
            m.undo_merge(db, 'CASE-202')
            return m.root(db, 'CASE-203')
        self.assertEqual(build(False), 'CASE-202')
        self.assertEqual(build(True), 'CASE-201')

    def test_refund_on_the_absorbed_case_needs_a_person(self):
        self.db.execute("insert into refunds values ('CASE-202', 'ORDER-88/1', 1895)")
        self.refused('NEEDS_PERSON', self.merge, 'CASE-202', 'CASE-201')
        self.assertEqual(self.merge('CASE-202', 'CASE-201', approved_by='Geetha'), 'CASE-201')


if __name__ == '__main__':
    unittest.main()
