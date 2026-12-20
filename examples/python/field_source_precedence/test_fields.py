"""Author: Sandeep Belgavi."""
import unittest

import fields as f


class FieldPrecedenceTest(unittest.TestCase):
    def setUp(self):
        self.db = f.connect()

    def w(self, value, source, name='category'):
        return f.write(self.db, 'C', name, value, source, source)

    def test_agent_cannot_undo_a_person(self):
        self.w('late', 'agent')
        self.assertEqual(self.w('damaged', 'person'), 'applied')
        self.assertEqual(self.w('late', 'agent'), 'suggested')
        self.assertEqual(f.value(self.db, 'C', 'category'), ('damaged', 'person'))

    def test_agent_may_refresh_its_own_value(self):
        self.w('late', 'agent')
        self.assertEqual(self.w('damaged', 'agent'), 'applied')

    def test_agreement_does_not_create_a_suggestion(self):
        self.w('damaged', 'person')
        self.assertEqual(self.w('damaged', 'agent'), 'unchanged')
        self.assertEqual(self.db.execute('select count(*) from suggestion').fetchone()[0], 0)

    def test_a_cleared_field_stays_empty(self):
        self.w('kn', 'agent', 'language')
        self.assertEqual(self.w(None, 'person', 'language'), 'applied')
        self.assertEqual(self.w('kn', 'agent', 'language'), 'suggested')
        self.assertEqual(f.value(self.db, 'C', 'language'), (None, 'person'))

    def test_order_is_per_field(self):
        self.w('lost', 'person', 'parcel_status')
        self.assertEqual(self.w('delivered', 'import', 'parcel_status'), 'applied')

    def test_person_confirming_an_agent_value_takes_ownership(self):
        self.w('late', 'agent')
        self.assertEqual(self.w('late', 'person'), 'applied')
        self.assertEqual(self.w('damaged', 'agent'), 'suggested')

    def test_release_hands_the_field_back(self):
        self.w('damaged', 'person')
        self.assertTrue(f.release(self.db, 'C', 'category', 'Geetha'))
        self.assertEqual(self.w('late', 'agent'), 'applied')

    def test_stale_suggestion_cannot_be_accepted(self):
        self.w('damaged', 'person')
        self.w('late', 'agent')
        self.w('question', 'person')
        self.assertFalse(f.accept(self.db, 'C', 'category', 'Geetha'))
        self.w('late', 'agent')
        self.assertTrue(f.accept(self.db, 'C', 'category', 'Geetha'))
        self.assertEqual(f.value(self.db, 'C', 'category'), ('late', 'person'))

    def test_nightly_runs(self):
        a, b = f.nightly('last_write'), f.nightly('precedence')
        self.assertEqual(a['kept'], 0)
        self.assertEqual(a['cleared_still_empty'], 0)
        self.assertEqual(b['kept'], b['corrections'])
        self.assertEqual(b['cleared_still_empty'], b['cleared'])


if __name__ == '__main__':
    unittest.main()
