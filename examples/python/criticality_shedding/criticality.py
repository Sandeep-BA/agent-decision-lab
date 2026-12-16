"""Criticality labels for agent tool calls, as shown in the guide. Author: Sandeep Belgavi.

The run's criticality is set once, where the agent's work starts, and is carried on every
tool call in a header. The backend admits lower criticalities only at lower utilization.
"""
CRITICALITY_HEADER = 'x-request-criticality'
ORDER = {'SHEDDABLE': 0, 'SHEDDABLE_PLUS': 1, 'CRITICAL': 2, 'CRITICAL_PLUS': 3}


def criticality_for_run(trigger: str) -> str:
    """Set once, where the agent's work starts; the agent cannot change it."""
    return {'chat_turn': 'CRITICAL', 'case_sweep': 'SHEDDABLE_PLUS'}.get(trigger, 'SHEDDABLE')


def tool_headers(run_criticality: str) -> dict:
    return {CRITICALITY_HEADER: run_criticality}


def admit(criticality: str, utilization: float) -> bool:
    """Higher criticalities keep working at higher utilization."""
    limits = {'SHEDDABLE': 0.70, 'SHEDDABLE_PLUS': 0.80, 'CRITICAL': 0.95, 'CRITICAL_PLUS': 1.00}
    return utilization < limits.get(criticality, 0.70)
