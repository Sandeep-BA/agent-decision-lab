"""Find legacy lc:1 constructors in 'json' checkpoint rows that langgraph-checkpoint 4.4.1 will not revive.
Author: Sandeep Belgavi. Synthetic rows only; run against a copy of your checkpoint table in staging.

For every row of type 'json', walk the payload for constructor envelopes, map each legacy id to the import
path the serializer checks, load the row with the configured serializer and report which values came back as
raw envelope dictionaries, together with the exact allowed_json_modules entry each would need.
"""
import argparse, json, logging
import importlib.metadata as md
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer, LC_REVIVER

logging.getLogger('langgraph').setLevel(logging.CRITICAL)

ROWS = [
    {'thread': 'CASE-6001', 'type': 'json', 'state': {'lc': 1, 'type': 'constructor', 'id': ['langchain', 'schema', 'messages', 'HumanMessage'], 'kwargs': {'content': 'Where is order 1042?'}}},
    {'thread': 'CASE-6002', 'type': 'json', 'state': {'lc': 1, 'type': 'constructor', 'id': ['langchain', 'schema', 'agent', 'AgentAction'], 'kwargs': {'tool': 'refund', 'tool_input': {'order': 1042}, 'log': ''}}},
    {'thread': 'CASE-6003', 'type': 'json', 'state': {'lc': 1, 'type': 'constructor', 'id': ['langchain', 'prompts', 'prompt', 'PromptTemplate'], 'kwargs': {'template': 'Case {case}', 'input_variables': ['case']}}},
    {'thread': 'CASE-6004', 'type': 'msgpack', 'state': None},
]


def envelopes(obj):
    if isinstance(obj, dict):
        if obj.get('lc') in (1, 2) and obj.get('type') == 'constructor' and obj.get('id'):
            yield obj
        for v in obj.values():
            yield from envelopes(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from envelopes(v)


def needed_entry(envelope):
    key = tuple(envelope['id'])
    return tuple(LC_REVIVER.import_mappings.get(key, key)) if envelope.get('lc') == 1 else key


def scan(rows, allowed=None):
    serde = JsonPlusSerializer(allowed_json_modules=allowed) if allowed else JsonPlusSerializer()
    report = []
    for row in rows:
        if row['type'] != 'json':
            report.append({'thread': row['thread'], 'type': row['type'], 'result': 'not a json row'})
            continue
        value = serde.loads_typed(('json', json.dumps({'state': row['state']}).encode()))['state']
        raw = isinstance(value, dict) and value.get('type') == 'constructor'
        report.append({'thread': row['thread'], 'type': 'json', 'revived_as': type(value).__name__,
                       'raw_envelope': raw, 'needs': [list(needed_entry(e)) for e in envelopes(row['state'])] if raw else []})
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--allow', action='append', default=[], help='dotted class path to allow, e.g. langchain_core.agents.AgentAction')
    a = ap.parse_args()
    allowed = [tuple(x.split('.')) for x in a.allow] or None
    print(json.dumps({'langgraph-checkpoint': md.version('langgraph-checkpoint'), 'allowed': a.allow, 'rows': scan(ROWS, allowed)}, indent=1))


if __name__ == '__main__':
    main()
