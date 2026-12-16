# mcp_unknown_tool_arguments

**Author: Sandeep Belgavi**

Companion to the guide *MCP Tool Arguments: Misspelled Keys Are Silently Ignored Unless You Close the Schema* on
aicassindra.com (https://aicassindra.com/blogs/mcp/mcp_tool_input_schema_unknown_arguments.html).

- `extra_args_probe.py` measures what an MCP Python SDK 2.3.0 server does with unknown, camel-case and string-typed
  arguments, and with a nested pydantic model that forbids extra fields. Client and server run in one process.
- `strict_server.py` subclasses `MCPServer` so every tool call is checked against the tool's advertised
  `inputSchema` before the SDK binds the arguments. Unknown keys return `isError: true` with the closest valid names,
  and `tools/list` advertises `"additionalProperties": false`. Its `close_case` tool defaults `notify_customer` to the
  safe value, `False`.

The help-desk tools and case ids are synthetic (a fictional book store).

Files: extra_args_probe.py, strict_server.py, test_strict_server.py, recorded_probe_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13.5 on Windows 11.

```
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt                    # mcp 2.3.0, pydantic 2.14.4
```

## Run

```
python extra_args_probe.py
python strict_server.py
python -m unittest -v
```

## Expected results

From `recorded_probe_output.txt`, default SDK behaviour:

| Arguments sent to close_case | isError | notify_customer seen by the tool |
| --- | --- | --- |
| `notify_customer: false` | false | False |
| `notify_custmer: false` | false | True (default) |
| `notifyCustomer: false` | false | True (default) |
| `notify_customer: "false"` | false | False (string coerced) |

A nested model with `extra='forbid'` rejects a misspelled key inside it (`Extra inputs are not permitted`), but an
extra key next to `args` at the top level is ignored.

`python strict_server.py` prints:

```
{
 "advertised_additionalProperties": false,
 "is_error": true,
 "text": "unknown arguments ['notify_custmer']; did you mean {'notify_custmer': ['notify_customer']}?",
 "tool_calls": []
}
```

The SDK also logs one INFO line per rejected call to stderr.

## Tests

Six tests, all passing with mcp 2.3.0 and pydantic 2.14.4: misspelled and camel-case keys ignored by default, string
coercion, the nested strict model and its open outer object, the strict server's rejection with a hint and no tool
call, correct calls still working, and the closed advertised schema.

## Limitations

- `StrictMCPServer` overrides `call_tool` and `list_tools` and reads the SDK's internal `_tool_input_schema`. A later
  SDK release may rename these; pin the version and re-run the tests when upgrading.
- Only top-level keys are checked against the schema. Nested objects need `extra='forbid'` models or a full JSON
  Schema validator.
- Type strictness (rejecting `"false"` for a boolean) is a separate choice and is not changed here.
