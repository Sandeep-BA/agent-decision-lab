"""Turn a LocalAI 5.0 conversion report into a review inventory and a one-at-a-time enable plan. Author: Sandeep Belgavi.

LocalAI 5.0.0 (released 18 November 2026) converts old agents, scheduled tasks, MCP servers and Telegram connectors
into saved agents, triggers, MCP connectors and connector bindings, switches every converted trigger, connector and
binding off, and returns a report from GET /api/chats/conversion with each item's kind, name, status (converted,
skipped, failed, dropped) and reason. This module reads a report in that documented shape plus the operator's own
inventory of what the old installation did, and produces:

- findings: items that need a decision before anything is switched on (dropped settings, failed items, renames,
  triggers that fell back to UTC, automation the old system had that the report does not mention);
- an enable plan: one switch per step, connectors before the triggers that use them, each step with the check that
  must pass before the next one.

The fixtures are synthetic and written in the documented field names; the exact JSON layout of a real report may
differ, so adapt load_report to the response you get. No LocalAI server is contacted.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORDER = {'connector': 0, 'trigger': 1}
CHECKS = {
    'connector:mcp': 'list the connector tools from a test chat and confirm the address and token belong to this deployment',
    'connector:telegram': 'read the allowlist, confirm every entry is a current admin, and send one test message from an allowed account',
    'trigger': 'confirm the schedule and its time zone, run it once by hand against a scratch project, read the chat it produced',
}


def load(name):
    return json.loads((HERE / 'fixtures' / name).read_text(encoding='utf-8'))


def classify(item):
    reason = (item.get('reason') or '').lower()
    out = []
    if item['status'] == 'failed':
        out.append('failed: retried at the next start; fix the cause first (' + item.get('reason', '') + ')')
    if item['status'] == 'dropped':
        out.append('dropped for good: re-create by hand or accept the loss (' + item.get('reason', '') + ')')
    if 'renamed to' in reason:
        out.append('renamed: update anything that refers to the old name (' + item['reason'] + ')')
    if item['kind'] == 'trigger' and 'utc' in reason:
        out.append('time zone fell back to UTC: the schedule will fire at a different local hour')
    if item['status'] == 'converted' and 'dropped:' in reason:
        out.append('converted without some settings: ' + item['reason'])
    if item['kind'] == 'connector' and 'left out' in reason:
        out.append('allowlist changed during conversion: ' + item['reason'] + '; decide who should be allowed before switching on')
    if item['kind'] == 'chat' and 'not kept' in reason:
        out.append('history incomplete: ' + item['reason'])
    return out


def review(report, inventory):
    findings, plan = [], []
    reported = {(i['kind'], i['name']) for i in report}
    for item in report:
        for f in classify(item):
            findings.append({'kind': item['kind'], 'name': item['name'], 'finding': f})
    for old in inventory:
        if (old['expected_kind'], old['expected_name']) not in reported:
            findings.append({'kind': old['expected_kind'], 'name': old['expected_name'],
                             'finding': 'not in the conversion report: ' + old['what_it_did']})
    blocked = {(f['kind'], f['name']) for f in findings if f['finding'].startswith(('failed', 'dropped', 'time zone', 'not in', 'allowlist'))}
    candidates = [i for i in report if i['kind'] in ORDER and i['status'] == 'converted']
    for item in sorted(candidates, key=lambda i: (ORDER[i['kind']], i['name'])):
        key = (item['kind'], item['name'])
        check = CHECKS['trigger'] if item['kind'] == 'trigger' else CHECKS['connector:' + item.get('connector_type', 'mcp')]
        plan.append({'step': len(plan) + 1, 'switch_on': f"{item['kind']} {item['name']}",
                     'wait_for': 'resolve the findings above first' if key in blocked else None,
                     'check_before_next_step': check})
    return {'items_in_report': len(report), 'still_off_by_design': len(candidates),
            'findings': findings, 'enable_plan': plan,
            'blocked_steps': sum(1 for p in plan if p['wait_for'])}
