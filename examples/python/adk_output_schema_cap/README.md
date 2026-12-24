# adk_output_schema_cap

**Author: Sandeep Belgavi**

Companion to the guide *ADK Python 2.17 Drops MCP Output Schemas Over 16,384 Characters* on aicassindra.com
(https://aicassindra.com/blogs/adk/adk_python_2_17_mcp_output_schema_cap.html).

`schema_budget.py` reads a `tools/list` result and predicts, per MCP tool, whether google-adk 2.17.0 sends the output schema to the model or drops it (compact JSON longer than 16,384 characters, counted with `ensure_ascii=False`), and whether removing descriptions would bring it under the cap. `probe_adk.py` checks the rule against the installed package; `measured_adk_2_16_1.json` and `measured_adk_2_17_0.json` are its outputs. `make_fixture.py` writes the synthetic `tools_list.json`.

All data is synthetic (Belgavi's Book Store). No secrets are needed: `.env.example` is empty on purpose.

Files: schema_budget.py, probe_adk.py, make_fixture.py, tools_list.json, measured_adk_2_16_1.json, measured_adk_2_17_0.json, test_schema_budget.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13.5 on Windows 11. The comparison test and probe_adk.py need google-adk[mcp] 2.17.0 and mcp 2.4.1 (requirements.txt); they build declarations offline and call no model.

## Run

```
python schema_budget.py
python schema_budget.py path/to/tools_list.json
python -m unittest -v
pip install -r requirements.txt
python -m unittest -v
python probe_adk.py
```

## Expected output

```
get_case                  115 chars  2.16.1: sent      2.17.0: sent      without descriptions:    115 (fits)
add_note                    0 chars  2.16.1: no schema 2.17.0: no schema without descriptions:      0 (-)
list_order_lines        17522 chars  2.16.1: sent      2.17.0: dropped   without descriptions:  13452 (fits)
export_catalog          26282 chars  2.16.1: sent      2.17.0: dropped   without descriptions:  20172 (still over)
localized_blurb         12074 chars  2.16.1: sent      2.17.0: sent      without descriptions:     57 (fits)
```

## Tests

Five tests of the rule (boundary, 2.16 behaviour, characters not bytes, fixture report, description stripping); a sixth runs when google-adk 2.17 is installed and compares the pre-flight with McpTool._get_declaration() for 15 tool and setting combinations.

## Limitations

- The rule mirrors google-adk 2.17.0; later versions may change the cap or the measurement.
- It applies only when the JSON_SCHEMA_FOR_FUNC_DECL feature is enabled, which is the default.
- The cap is per tool; it is not a budget for the whole request.
