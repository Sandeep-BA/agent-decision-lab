"""A tiny hierarchical state machine around an agent loop. Author: Sandeep Belgavi.

Original teaching example, standard library only. It implements three statechart ideas from Harel (1987)
and the W3C SCXML recommendation (2015) in under 100 lines:
  1. compound states: transitions declared on the parent 'working' apply to every child (plan, act, observe);
  2. inner-first priority: a child that handles the same event wins over its ancestors (SCXML selectTransitions);
  3. a shallow history state: 'working.H' re-enters the child that was active when 'working' was exited.
The agent itself is not modelled; events stand in for its outputs. A flat loop is included for comparison.
"""
from dataclasses import dataclass, field

PARENT = {'plan': 'working', 'act': 'working', 'observe': 'working', 'compensating': None,
          'working': None, 'awaiting_human': None, 'done': None, 'cancelled': None, 'timed_out': None}
INITIAL = {'working': 'plan'}
# (state, event) -> target. Targets ending in '.H' mean 'history of that compound state'.
TRANSITIONS = {
    ('plan', 'planned'): 'act',
    ('act', 'tool_ok'): 'observe',
    ('act', 'cancel'): 'compensating',          # inner-first: an in-flight tool call must be compensated first
    # 'compensating' sits outside 'working', so a deadline or a second cancel cannot interrupt the undo.
    ('compensating', 'compensated'): 'cancelled',
    ('observe', 'need_more'): 'plan',
    ('observe', 'goal_met'): 'done',
    # Declared once on the parent; they apply to plan, act and observe alike.
    ('working', 'cancel'): 'cancelled',
    ('working', 'deadline'): 'timed_out',
    ('working', 'escalate'): 'awaiting_human',
    ('awaiting_human', 'resume'): 'working.H',
    ('awaiting_human', 'reject'): 'cancelled',
}


@dataclass
class Machine:
    state: str = 'plan'
    history: dict = field(default_factory=dict)
    log: list = field(default_factory=list)

    def ancestors(self, s):
        out = []
        while s is not None:
            out.append(s)
            s = PARENT[s]
        return out

    def send(self, event):
        for s in self.ancestors(self.state):          # the atomic state first, then each ancestor
            target = TRANSITIONS.get((s, event))
            if target is None:
                continue
            base = target[:-2] if target.endswith('.H') else target
            path = self.ancestors(self.state)
            for i, a in enumerate(path[1:], 1):          # compound states this transition exits: record the active child
                if a in INITIAL and a not in self.ancestors(base):
                    self.history[a] = path[i - 1]         # shallow history: the immediate child of 'a'
            if target.endswith('.H'):
                target = self.history.get(base, INITIAL[base])
            elif target in INITIAL:
                target = INITIAL[target]
            self.log.append(f'{self.state} --{event}--> {target} (declared on {s})')
            self.state = target
            return True
        self.log.append(f'{self.state} ignores {event}')
        return False


def flat_transition_count(children=('plan', 'act', 'observe'), cross_cutting=('cancel', 'deadline', 'escalate')):
    """A flat loop must repeat every cross-cutting transition on every step state."""
    return len(children) * len(cross_cutting)


def run(events):
    m = Machine()
    for e in events:
        m.send(e)
    return m


SCENARIOS = {
    'happy_path': ['planned', 'tool_ok', 'goal_met'],
    'deadline_while_observing': ['planned', 'tool_ok', 'deadline'],
    'escalate_then_resume_in_act': ['planned', 'escalate', 'resume', 'tool_ok', 'goal_met'],
    'cancel_during_tool_call': ['planned', 'cancel', 'compensated'],
    'cancel_while_planning': ['cancel'],
    'event_after_done': ['planned', 'tool_ok', 'goal_met', 'deadline'],
    'deadline_during_compensation': ['planned', 'cancel', 'deadline', 'compensated'],
    'resume_without_history_starts_at_plan': ['escalate', 'resume'],
}

if __name__ == '__main__':
    import json
    out = {k: {'final': (m := run(v)).state, 'log': m.log} for k, v in SCENARIOS.items()}
    out['transitions_declared'] = {'statechart_cross_cutting': 3, 'flat_loop_cross_cutting': flat_transition_count()}
    print(json.dumps(out, indent=2))
