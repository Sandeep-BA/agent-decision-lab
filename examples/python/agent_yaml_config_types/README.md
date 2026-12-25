# agent_yaml_config_types

**Author: Sandeep Belgavi**

Companion to the guide *Agent Edits to YAML Config Change Types Unless a Schema Owns Them* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_config_edits_yaml_types.html).

An agent edits the support-desk settings file of Belgavi's Book Store by writing YAML text. `yaml_types.py` loads the same eleven values with a YAML 1.1 loader (PyYAML `safe_load`) and a YAML 1.2 loader (ruamel.yaml `typ='safe'`) and prints what type each became: `no` turns into `False` in one and stays a string in the other, `0755` becomes 493 or 755, `22:30` becomes 1350 (base-60) or a string, and an unquoted `Hello: welcome` breaks the whole file. It then applies the same edit through a schema that owns every key: the patch is validated (type, allowed keys), rendered with quoted strings and re-read by both parsers to prove the values round-trip.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: yaml_types.py, test_yaml_types.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer. PyYAML 6.0.5 and ruamel.yaml 0.19.1 from requirements.txt (recorded with Python 3.13.5 on Windows 11).

## Run

```
pip install -r requirements.txt
python yaml_types.py
python -m unittest -v
```

## Expected output

See `expected_output.txt`: the per-value table for both loaders, the parse error for the unquoted greeting, then the schema-owned patch that reads back equal in both.

## Tests

Six tests: the schema refuses YAML 1.1 booleans such as `no`, floats for an integer setting and unknown keys; strings that look like other types are quoted; a patch leaves other keys alone; and the rendered file round-trips through both parsers (skipped if the libraries are missing).

## Limitations

- Two loaders, one version each. Other parsers (Go, Java, Rust) have their own resolution rules and were not run.
- The schema is a small validator written for this example, not JSON Schema or a typed config library.
- Comments and key order are not preserved by the rendered patch.
