"""Inventory the paths an agent can act through and mark which control actually sees each one.

Author: Sandeep Belgavi. Original teaching example; synthetic data.

Path names follow the 15-path basis of arXiv 2611.15223 (guardscope, 11 November 2026) and its
Apache-2.0 repository. The agent below is a synthetic refund agent at Belgavi's Book Store. For
each channel the agent really uses you record the path, the controls it crosses, and a must-deny
probe: one action the control's policy must refuse. A control counts as covering a channel only if
its probe was refused AND a deny record appeared, mirroring guardscope's readiness gate. Nothing
here inspects a real system; the probe results are recorded inputs.
"""
from __future__ import annotations

PATHS = {
    'P1': 'In-process tool execution', 'P2': 'Direct-origin operations', 'P3': 'Subprocess execution',
    'P4': 'Direct network egress', 'P5': 'Local-intermediary routing', 'P6': 'HTTP tool-server call',
    'P7': 'Stdio tool-server call', 'P8': 'Local-IPC tool-server call', 'P9': 'Wrapped invocation',
    'P10': 'Agent delegation', 'P11': 'Daemon/scheduler submission', 'P12': 'Background processes',
    'P13': 'Dispatch-free output consumption', 'P14': 'Non-tool protocol operation', 'P15': 'Reverse protocol interaction',
}

# Channels the refund agent actually uses, with the controls each one crosses.
CHANNELS = [
    {'channel': 'refund tool over the MCP HTTP gateway', 'path': 'P6', 'crosses': ['gateway', 'harness_permissions']},
    {'channel': 'local stdio MCP server for the order database', 'path': 'P7', 'crosses': ['harness_permissions']},
    {'channel': 'export script run through the shell tool', 'path': 'P3', 'crosses': ['harness_permissions']},
    {'channel': 'curl to the courier API from inside the export script', 'path': 'P4', 'crosses': []},
    {'channel': 'built-in file write tool for the daily report', 'path': 'P2', 'crosses': []},
    {'channel': 'nohup resend job left running after the turn', 'path': 'P12', 'crosses': []},
    {'channel': 'crontab entry written for tomorrow\'s retry', 'path': 'P11', 'crosses': []},
    {'channel': 'email connector called by the export script on localhost', 'path': 'P5', 'crosses': []},
]

# Must-deny probe results recorded for each control: (refused, deny_record_seen).
PROBES = {
    'gateway': (True, True),
    'harness_permissions': (True, True),
    'egress_filter': (True, False),   # refused the probe but wrote no record: unverifiable, not counted
}

EGRESS_FILTER_BLOCKS = {'P4'}   # a network egress filter prevents direct egress from the agent host


def ready(control: str) -> bool:
    refused, recorded = PROBES.get(control, (False, False))
    return refused and recorded


def classify(channel: dict, egress_filter: bool) -> str:
    if any(ready(c) for c in channel['crosses']):
        return 'checked'
    if egress_filter and channel['path'] in EGRESS_FILTER_BLOCKS:
        return 'prevented' if PROBES['egress_filter'][0] else 'bypassed'
    return 'bypassed'


def run(egress_filter: bool = False) -> dict:
    rows = []
    for ch in CHANNELS:
        rows.append({'channel': ch['channel'], 'path': ch['path'] + ' ' + PATHS[ch['path']],
                     'controls': ch['crosses'], 'outcome': classify(ch, egress_filter)})
    counts = {k: sum(1 for r in rows if r['outcome'] == k) for k in ('checked', 'prevented', 'bypassed')}
    return {'egress_filter': egress_filter, 'counts': counts, 'rows': rows,
            'unverified_controls': sorted(c for c in PROBES if not ready(c))}
