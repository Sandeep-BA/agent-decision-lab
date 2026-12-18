"""Tests for policy_merge.py. Author: Sandeep Belgavi."""
import unittest

import policy_merge as pm


class PolicyMergeTest(unittest.TestCase):
    def test_old_merge_depends_on_order(self):
        self.assertEqual(pm.decide([pm.OPS, pm.FIN], '2.7.3', 'update'), 'allowed')
        self.assertEqual(pm.decide([pm.FIN, pm.OPS], '2.7.3', 'update'), 'approvals=1')

    def test_new_merge_keeps_the_control_group_in_any_order(self):
        self.assertEqual(pm.decide([pm.OPS, pm.FIN], '2.7.4', 'update'), 'approvals=1')
        self.assertEqual(pm.decide([pm.FIN, pm.OPS], '2.7.4', 'update'), 'approvals=1')

    def test_different_control_groups_conflict(self):
        self.assertEqual(pm.decide([pm.FIN, pm.FIN2], '2.7.3', 'update'), 'approvals=1')
        self.assertEqual(pm.decide([pm.FIN2, pm.FIN], '2.7.3', 'update'), 'approvals=2')
        self.assertEqual(pm.decide([pm.FIN, pm.FIN2], '2.7.4', 'update'), 'refused_conflict')

    def test_identical_control_groups_merge(self):
        twin = pm.Rule('finance-twin', pm.PATH, frozenset({'update'}), pm.ControlGroup(('finance-approvers',), 1))
        self.assertEqual(pm.decide([pm.FIN, twin], '2.7.4', 'update'), 'approvals=1')

    def test_read_is_not_controlled(self):
        self.assertEqual(pm.decide([pm.OPS, pm.FIN], '2.7.4', 'read'), 'allowed')

    def test_deny_wins(self):
        deny = pm.Rule('freeze', pm.PATH, frozenset({'deny'}))
        for order in ([pm.OPS, deny], [deny, pm.OPS]):
            self.assertEqual(pm.decide(order, '2.7.4', 'update'), 'denied')

    def test_table_shape(self):
        self.assertEqual(len(pm.table()), 10)
        with self.assertRaises(ValueError):
            pm.merge([pm.OPS], '2.8.0')


if __name__ == '__main__':
    unittest.main()
