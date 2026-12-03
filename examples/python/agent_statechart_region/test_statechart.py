"""Tests for statechart.py. Author: Sandeep Belgavi."""
import unittest
from statechart import run, SCENARIOS, flat_transition_count, TRANSITIONS


class Statechart(unittest.TestCase):
    def final(self, name):
        return run(SCENARIOS[name]).state

    def test_parent_transitions_apply_to_every_step(self):
        for prefix in ([], ['planned'], ['planned', 'tool_ok']):          # in plan, act and observe
            self.assertEqual(run(prefix + ['deadline']).state, 'timed_out', prefix)
            self.assertEqual(run(prefix + ['escalate']).state, 'awaiting_human', prefix)

    def test_inner_first_priority(self):
        self.assertEqual(run(['planned', 'cancel']).state, 'compensating')  # act handles cancel itself
        self.assertEqual(run(['cancel']).state, 'cancelled')                # plan falls through to the parent

    def test_history_resumes_the_interrupted_step(self):
        self.assertEqual(run(['planned', 'tool_ok', 'escalate', 'resume']).state, 'observe')
        self.assertEqual(run(['planned', 'escalate', 'resume']).state, 'act')
        self.assertEqual(self.final('resume_without_history_starts_at_plan'), 'plan')

    def test_compensation_is_not_interrupted(self):
        m = run(SCENARIOS['deadline_during_compensation'])
        self.assertEqual(m.state, 'cancelled')
        self.assertIn('compensating ignores deadline', m.log)

    def test_terminal_states_ignore_events(self):
        self.assertEqual(self.final('event_after_done'), 'done')

    def test_declaration_count(self):
        parent_rules = [k for k in TRANSITIONS if k[0] == 'working']
        self.assertEqual(len(parent_rules), 3)
        self.assertEqual(flat_transition_count(), 9)


    def test_full_grid_matches_the_article(self):
        reach = {'plan': [], 'act': ['planned'], 'observe': ['planned', 'tool_ok'],
                 'compensating': ['planned', 'cancel'], 'awaiting_human': ['escalate']}
        expected = {
            'plan': {'cancel': 'cancelled', 'deadline': 'timed_out', 'escalate': 'awaiting_human'},
            'act': {'cancel': 'compensating', 'deadline': 'timed_out', 'escalate': 'awaiting_human'},
            'observe': {'cancel': 'cancelled', 'deadline': 'timed_out', 'escalate': 'awaiting_human'},
            'compensating': {'cancel': 'compensating', 'deadline': 'compensating', 'escalate': 'compensating'},
            'awaiting_human': {'cancel': 'awaiting_human', 'deadline': 'awaiting_human', 'escalate': 'awaiting_human'}}
        for state, events in expected.items():
            for event, target in events.items():
                self.assertEqual(run(reach[state] + [event]).state, target, (state, event))
            if state in ('plan', 'act', 'observe'):
                self.assertEqual(run(reach[state] + ['escalate', 'resume']).state, state)


if __name__ == '__main__':
    unittest.main()
