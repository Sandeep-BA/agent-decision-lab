"""Expected outcomes for this example. Author: Sandeep Belgavi."""
import json
import unittest

import binding
import example


class MassAssignment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = example.main()

    def test_matches_recorded_output(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(json.loads(json.dumps(self.r)), json.load(f))

    def test_binding_everything_lets_eight_requests_change_protected_fields(self):
        self.assertEqual(self.r['bind_everything']['requests_that_changed_a_protected_field'],
                         ['A01', 'A02', 'A03', 'A04', 'A05', 'A06', 'A07', 'A08'])

    def test_denylist_misses_case_variants_and_fields_added_later(self):
        self.assertEqual(self.r['bind_with_denylist']['requests_that_changed_a_protected_field'], ['A02', 'A04', 'A05', 'A06', 'A08'])

    def test_input_model_changes_nothing_protected_and_accepts_the_legitimate_change(self):
        m = self.r['bind_input_model']
        self.assertEqual(m['requests_that_changed_a_protected_field'], [])
        self.assertEqual(m['requests_that_stored_an_unknown_key'], [])
        self.assertNotIn('A00', m['requests_rejected'])
        rec, err = binding.bind_input_model(binding.new_record(), {'display_name': 'Jenya B', 'marketing_opt_in': True})
        self.assertIsNone(err)
        self.assertEqual((rec['display_name'], rec['marketing_opt_in'], rec['role']), ('Jenya B', True, 'customer'))

    def test_strict_types_reject_a_string_boolean(self):
        self.assertEqual(self.r['bind_input_model']['cases']['A10']['rejected'], ['marketing_opt_in: bool_type'])

    def test_whole_request_is_rejected_when_one_field_is_not_allowed(self):
        rec, err = binding.bind_input_model(binding.new_record(), {'display_name': 'Jenya', 'role': 'staff'})
        self.assertEqual(err, ['role: extra_forbidden'])
        self.assertEqual(rec['display_name'], 'Jenya')


if __name__ == '__main__':
    unittest.main()
