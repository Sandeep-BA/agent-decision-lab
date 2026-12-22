# strict_optional_arguments

**Author: Sandeep Belgavi**

Companion to the guide *Strict Tool Schemas Turned Optional MCP Arguments Into Mandatory Ones* on aicassindra.com
(https://aicassindra.com/blogs/mcp/strict_schema_optional_mcp_arguments_agents_0_29.html).

`strict_args.py` converts one MCP tool schema with and without `convert_schemas_to_strict`, sends the smallest argument object that the converted schema accepts, and records what an in-process stand-in server receives. `server_styles.py` publishes one optional choice in three Python spellings with the MCP Python SDK and shows which of them can still be left out; `still_mandatory` finds the others in any schema.

Files: strict_args.py, server_styles.py, test_strict_args.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with openai-agents 0.28.0 and 0.29.0, each in its own virtual environment, with Python 3.13 on Windows 11. No model is called and no key is needed.

## Run

On Linux or macOS, use `.venv-new/bin/python` in place of `.venv-new/Scripts/python`.

```
python -m venv .venv-new && .venv-new/Scripts/python -m pip install -r requirements.txt
.venv-new/Scripts/python strict_args.py
.venv-new/Scripts/python -m unittest -v
python -m venv .venv-old && .venv-old/Scripts/python -m pip install openai-agents==0.28.0 mcp==2.4.0
.venv-old/Scripts/python strict_args.py
.venv-new/Scripts/python server_styles.py
```

## Expected output

```
openai-agents 0.28.0
convert_schemas_to_strict = False
  strict    false
  required  ["case_id"]
  first     {"type": "integer", "minimum": 1}
  sort      {"enum": ["oldest", "newest"]}
  sent      {"case_id": "CASE-9402"}
  received  {"case_id": "CASE-9402"}
  answer    "ok"
convert_schemas_to_strict = True
  strict    true
  required  ["case_id", "first", "last", "assignee", "sort", "filter"]
  first     {"type": "integer", "minimum": 1}
  sort      {"enum": ["oldest", "newest"]}
  sent      {"case_id": "CASE-9402", "first": 1, "last": 1, "assignee": null, "sort": "oldest", "filter": {"author": "CASE-9402"}}
  received  {"case_id": "CASE-9402", "first": 1, "last": 1, "assignee": null, "sort": "oldest", "filter": {"author": "CASE-9402"}}
  answer    "error: first and last cannot be used together"

openai-agents 0.29.0
convert_schemas_to_strict = False
  strict    false
  required  ["case_id"]
  first     {"type": "integer", "minimum": 1}
  sort      {"enum": ["oldest", "newest"]}
  sent      {"case_id": "CASE-9402"}
  received  {"case_id": "CASE-9402"}
  answer    "ok"
convert_schemas_to_strict = True
  strict    true
  required  ["case_id", "first", "last", "assignee", "sort", "filter"]
  first     {"anyOf": [{"type": "integer", "minimum": 1}, {"type": "null"}]}
  sort      {"enum": ["oldest", "newest"]}
  sent      {"case_id": "CASE-9402", "first": null, "last": null, "assignee": null, "sort": "oldest", "filter": null}
  received  {"case_id": "CASE-9402", "assignee": null, "sort": "oldest"}
  answer    "ok"

openai-agents 0.29.0 mcp 2.4.0
literal
  published        {"default": "oldest", "enum": ["oldest", "newest"], "type": "string"}
  strict           true
  can_be_left_out  true
  still_mandatory  []
enum_class
  published        {"$ref": "#/$defs/Sort", "default": "oldest"}
  strict           true
  can_be_left_out  false
  still_mandatory  ["sort"]
optional_enum
  published        {"anyOf": [{"$ref": "#/$defs/Sort"}, {"type": "null"}], "default": null}
  strict           false
  can_be_left_out  true
  still_mandatory  []
```

## Tests

Six tests: no conversion, every property required after conversion, the invented values on 0.28.0, the omitted values on 0.29.0, and two remaining cases on 0.29.0 (a declared null and an enum without a type), and the three Python spellings. Tests for the other version are skipped.

## Limitations

- The script plays the model and always sends the smallest accepted object; a real model may choose other values.
- One tool schema; keywords that the converter does not support are not covered.
- The stand-in server runs in process, without a transport.
