"""What an agent-written YAML value turns into, and a schema-owned patch that keeps the type.

Author: Sandeep Belgavi. Companion to *Agent Edits to YAML Config Change Types Unless a Schema
Owns Them*. Synthetic config for the Belgavi's Book Store help desk. Offline.

Run `python yaml_types.py` for the measured table (needs PyYAML and ruamel.yaml from
requirements.txt). `apply_patch` and `render` use the standard library only.
"""
import json
import re
import sys

# Values an agent proposed for the help-desk config, written into a template as plain text.
PROPOSALS = [
    ('auto_close_enabled', 'no'),
    ('escalation_channel', 'on'),
    ('region_code', 'NO'),
    ('export_file_mode', '0755'),
    ('max_refund', '1e3'),
    ('quiet_hours_start', '22:30'),
    ('catalogue_version', '1.10'),
    ('holiday', '2026-12-25'),
    ('store_id', '00412'),
    ('empty_note', '~'),
    ('greeting', 'Hello: welcome'),
]

# The schema the service actually reads (owned by the service, not the agent).
SCHEMA = {
    'auto_close_enabled': 'bool', 'escalation_channel': 'str', 'region_code': 'str', 'export_file_mode': 'str',
    'max_refund': 'int', 'quiet_hours_start': 'str', 'catalogue_version': 'str', 'holiday': 'str',
    'store_id': 'str', 'empty_note': 'str', 'greeting': 'str',
}
BOOL_WORDS = {'true': True, 'false': False}
SAFE_PLAIN = re.compile(r'^[A-Za-z_][A-Za-z0-9_-]*$')
RESERVED_PLAIN = {'y', 'n', 'yes', 'no', 'on', 'off', 'true', 'false', 'null', '~'}


def naive_template(pairs):
    return ''.join(f'{k}: {v}\n' for k, v in pairs)


def coerce(key, raw):
    """Convert the agent's text to the type the schema owns, or raise."""
    want = SCHEMA.get(key)
    if want is None:
        raise KeyError(f'{key} is not a known setting')
    if want == 'bool':
        if raw.lower() not in BOOL_WORDS:
            raise ValueError(f'{key} must be true or false, got {raw!r}')
        return BOOL_WORDS[raw.lower()]
    if want == 'int':
        if not re.fullmatch(r'-?[0-9]+', raw):
            raise ValueError(f'{key} must be a whole number, got {raw!r}')
        return int(raw)
    return raw


def quote(value):
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, int):
        return str(value)
    if SAFE_PLAIN.match(value) and value.lower() not in RESERVED_PLAIN:
        return value
    return json.dumps(value, ensure_ascii=False)  # a JSON string is a valid YAML double-quoted scalar


def apply_patch(current, patch):
    """Schema-owned patch: every key must be known, every value is coerced, nothing else changes."""
    out = dict(current)
    errors = []
    for key, raw in patch.items():
        try:
            out[key] = coerce(key, raw)
        except (KeyError, ValueError) as e:
            errors.append(e.args[0])
    return out, errors


def render(config):
    return ''.join(f'{k}: {quote(v)}\n' for k, v in config.items())


def measure():
    import yaml
    from ruamel.yaml import YAML
    def one(loader, line):
        try:
            return repr(loader(line))
        except Exception as e:  # the parser's own error type differs per library
            return 'error: ' + str(e).splitlines()[0]
    ru_loader = YAML(typ='safe', pure=True).load
    rows = []
    for k, v in PROPOSALS:
        line = naive_template([(k, v)])
        rows.append({'key': k, 'agent_wrote': v,
                     'pyyaml_6_safe_load': one(lambda t: yaml.safe_load(t)[k], line),
                     'ruamel_0_19_safe': one(lambda t: ru_loader(t)[k], line)})
    whole = one(yaml.safe_load, naive_template(PROPOSALS))
    patched, errors = apply_patch({}, {k: v for k, v in PROPOSALS if k not in ('auto_close_enabled', 'max_refund')} | {'auto_close_enabled': 'false', 'max_refund': '1000'})
    rendered = render(patched)
    back_py = yaml.safe_load(rendered)
    back_ru = YAML(typ='safe', pure=True).load(rendered)
    return {'rows': rows, 'whole_file_pyyaml': whole, 'rendered': rendered, 'errors': errors,
            'round_trip_pyyaml_equal': back_py == patched, 'round_trip_ruamel_equal': back_ru == patched}


if __name__ == '__main__':
    import yaml
    import ruamel.yaml
    m = measure()
    print(f'PyYAML {yaml.__version__}, ruamel.yaml {ruamel.yaml.__version__}')
    for r in m['rows']:
        print(f"{r['key']:20} {r['agent_wrote']:>15}  PyYAML -> {r['pyyaml_6_safe_load']:28} ruamel -> {r['ruamel_0_19_safe']}")
    print('whole templated file, PyYAML:', m['whole_file_pyyaml'])
    print('schema patch rendered:')
    print(m['rendered'], end='')
    print('round trip equal (PyYAML, ruamel):', m['round_trip_pyyaml_equal'], m['round_trip_ruamel_equal'])
    print('rejected by the schema:', apply_patch({}, {'auto_close_enabled': 'no', 'max_refund': '1e3', 'refund_limit': '50'})[1])
    if sys.argv[1:] == ['--json']:
        print(json.dumps(m, indent=1))
