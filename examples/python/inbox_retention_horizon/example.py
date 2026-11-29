"""Author: Sandeep Belgavi. Inbox (idempotent consumer) retention against redelivery paths.

Original teaching model for the Belgavi's Book Store help desk, where an agent issues commands such as
"issue a refund for CASE-4102" and a consumer applies them. Each delivery names the hour it arrives,
the command id, the business intent it carries and the path that delivered it. The consumer keeps a
processed-key record for a retention period and skips a delivery whose key it still remembers.

No broker, database or model is contacted; every input is synthetic.
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

SOURCES = ('first', 'producer-retry', 'dlq-redrive', 'offset-reset', 'replan', 'backfill')


@dataclass(frozen=True)
class Delivery:
    hour: float
    command_id: str
    intent: str
    source: str


def parse(text: str) -> list[Delivery]:
    """Parse lines of the form: <hour> <command-id> <intent-key> <source>."""
    out = []
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        parts = line.split()
        if len(parts) != 4:
            raise ValueError(f'line {n}: expected "<hour> <command-id> <intent> <source>"')
        hour, cid, intent, source = parts
        try:
            h = float(hour)
        except ValueError:
            raise ValueError(f'line {n}: hour must be a number') from None
        if not 0 <= h <= 10000:
            raise ValueError(f'line {n}: hour must be from 0 to 10000')
        if source not in SOURCES:
            raise ValueError(f'line {n}: source must be one of {", ".join(SOURCES)}')
        out.append(Delivery(h, cid, intent, source))
    if not out:
        raise ValueError('enter at least one delivery')
    return sorted(out, key=lambda d: (d.hour, d.source != 'first'))


def simulate(deliveries: list[Delivery], retention_hours: float, key_mode: str = 'command',
             extend_on_duplicate: bool = False) -> dict:
    if key_mode not in ('command', 'intent'):
        raise ValueError('key_mode must be command or intent')
    if not 0 < retention_hours <= 10000:
        raise ValueError('retention must be more than 0 and at most 10000 hours')
    inbox: dict[str, float] = {}        # key -> hour the record was written (or refreshed)
    applied_intents: dict[str, float] = {}  # ground truth: intent -> first application hour
    first_key_hour: dict[str, float] = {}
    rows, trace = [], []
    caught = dup_applied = applied = 0
    required = 0.0
    for d in deliveries:
        key = d.command_id if key_mode == 'command' else d.intent
        stored = inbox.get(key)
        remembered = stored is not None and d.hour - stored <= retention_hours
        if key in first_key_hour:
            required = max(required, d.hour - first_key_hour[key])
        if remembered:
            caught += 1
            effect = 'skipped: key remembered'
            if extend_on_duplicate:
                inbox[key] = d.hour
            trace.append(f'{d.hour:g} h {d.command_id} via {d.source}: key {key} recorded at {stored:g} h is within {retention_hours:g} h; skipped.')
        else:
            applied += 1
            if d.intent in applied_intents:
                dup_applied += 1
                why = 'record purged' if stored is not None else 'new key for an applied intent'
                effect = f'APPLIED AGAIN: {why}'
                trace.append(f'{d.hour:g} h {d.command_id} via {d.source}: {why}; intent {d.intent} first applied at {applied_intents[d.intent]:g} h is applied a second time.')
            else:
                effect = 'applied'
                applied_intents[d.intent] = d.hour
                trace.append(f'{d.hour:g} h {d.command_id} via {d.source}: new key {key}; applied and recorded.')
            inbox[key] = d.hour
            first_key_hour.setdefault(key, d.hour)
        expires = inbox.get(key, 0) + retention_hours
        rows.append({'hour': d.hour, 'command': d.command_id, 'intent': d.intent, 'source': d.source,
                     'key': key, 'effect': effect, 'recordExpires': round(expires, 3)})
    setup = (f'Setup: retention {retention_hours:g} h, key = {"command id" if key_mode == "command" else "business intent"}, '
             f'duplicates {"refresh" if extend_on_duplicate else "do not refresh"} the record; {len(deliveries)} deliveries.')
    trace.insert(0, setup)
    verdict = 'safe' if dup_applied == 0 else 'duplicates applied'
    trace.append(f'Outcome: {applied} effects applied, {dup_applied} of them duplicates, {caught} duplicates caught. '
                 f'Longest gap from a key\'s first application to a later delivery: {required:g} h.')
    return {'metrics': {'verdict': verdict, 'applied': applied, 'duplicatesApplied': dup_applied, 'duplicatesCaught': caught,
                        'longestRedeliveryGapHours': required,
                        'retentionCoversGaps': 'yes' if required <= retention_hours else 'no'},
            'rows': rows, 'trace': trace}


def required_retention(windows: dict[str, float], skew_hours: float = 1.0) -> float:
    """The retention an inbox needs: the longest redelivery path plus clock skew."""
    return max(windows.values()) + skew_hours


def main(argv: list[str]) -> int:
    fixtures = json.loads((Path(__file__).with_name('fixtures.json')).read_text(encoding='utf-8'))
    report = {}
    for name, f in fixtures.items():
        r = simulate(parse(f['deliveries']), f['retentionHours'], f['keyMode'], f['extendOnDuplicate'])
        report[name] = r['metrics']
        print(name, json.dumps(r['metrics']))
    # Redelivery paths of a hypothetical deployment, in hours after the first send.
    windows = {'producer retries (at most 30 minutes)': 0.5,
               'SQS standard dead-letter queue, 14-day retention counted from the original send': 336,
               'SQS FIFO: up to 4 days in the source queue, then 14 days in the DLQ (timestamp resets)': 432,
               'consumer offset reset to the earliest offset of a 7-day log': 168}
    report['required_retention_hours'] = required_retention(windows)
    print('required retention for the listed paths:', report['required_retention_hours'], 'h')
    if '--write-expected' in argv:
        Path(__file__).with_name('expected.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
