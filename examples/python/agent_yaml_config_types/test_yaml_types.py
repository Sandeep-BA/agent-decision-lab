"""Tests for the YAML type companion. Author: Sandeep Belgavi."""
import unittest

import yaml_types as y


class SchemaPatchTest(unittest.TestCase):
    def test_coerce_refuses_yaml_1_1_booleans(self):
        with self.assertRaises(ValueError):
            y.coerce('auto_close_enabled', 'no')
        self.assertIs(y.coerce('auto_close_enabled', 'False'), False)

    def test_coerce_refuses_floats_for_an_integer_setting(self):
        with self.assertRaises(ValueError):
            y.coerce('max_refund', '1e3')
        self.assertEqual(y.coerce('max_refund', '1000'), 1000)

    def test_unknown_key_is_refused(self):
        _, errors = y.apply_patch({}, {'refund_limit': '50'})
        self.assertEqual(errors, ['refund_limit is not a known setting'])

    def test_strings_that_look_like_other_types_are_quoted(self):
        for value in ('no', 'on', 'NO', '0755', '22:30', '1.10', '2026-12-25', '00412', '~', 'Hello: welcome', 'Y'):
            self.assertTrue(y.quote(value).startswith('"'), value)
        self.assertEqual(y.quote('email'), 'email')

    def test_patch_leaves_other_keys_alone(self):
        out, errors = y.apply_patch({'greeting': 'Hi', 'store_id': '00412'}, {'greeting': 'Hello: welcome'})
        self.assertEqual(errors, [])
        self.assertEqual(out, {'greeting': 'Hello: welcome', 'store_id': '00412'})

    def test_round_trip_through_both_parsers(self):
        try:
            m = y.measure()
        except ImportError:
            self.skipTest('PyYAML and ruamel.yaml not installed')
        self.assertTrue(m['round_trip_pyyaml_equal'])
        self.assertTrue(m['round_trip_ruamel_equal'])
        rows = {r['key']: r for r in m['rows']}
        self.assertEqual(rows['auto_close_enabled']['pyyaml_6_safe_load'], 'False')
        self.assertEqual(rows['auto_close_enabled']['ruamel_0_19_safe'], "'no'")
        self.assertEqual(rows['store_id']['pyyaml_6_safe_load'], '266')
        self.assertEqual(rows['store_id']['ruamel_0_19_safe'], '412')
        self.assertEqual(rows['quiet_hours_start']['pyyaml_6_safe_load'], '1350')
        self.assertEqual(rows['max_refund']['pyyaml_6_safe_load'], "'1e3'")
        self.assertTrue(m['whole_file_pyyaml'].startswith('error: mapping values are not allowed here'))


if __name__ == '__main__':
    unittest.main()
