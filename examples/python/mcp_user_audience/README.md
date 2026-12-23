# mcp_user_audience

**Author: Sandeep Belgavi**

Companion to the guide *Pydantic AI 2.84 Keeps User-Only MCP Content Away From the Model* on aicassindra.com
(https://aicassindra.com/blogs/mcp/pydantic_ai_2_84_mcp_user_audience_blocks.html).

`probe.py` starts an in-process MCP server (MCP Python SDK 2.4.1) whose tool returns five text blocks that differ only in `annotations.audience`, and lets a Pydantic AI `FunctionModel` call it. It records which blocks reach the model and what `get_mcp_tool_result_metadata` keeps for the application. No model provider is contacted.

Files: probe.py, test_probe.py, expected_output_2.83.0.txt, expected_output_2.84.0.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13 on Windows 11, pydantic-ai-slim 2.83.0 and 2.84.0, each in its own virtual environment, and mcp 2.4.1. No key is needed.

## Run

On Linux or macOS, use `.venv-new/bin/python` in place of `.venv-new/Scripts/python`.

```
python -m venv .venv-new && .venv-new/Scripts/python -m pip install -r requirements.txt
.venv-new/Scripts/python probe.py
.venv-new/Scripts/python -m unittest -v
python -m venv .venv-old && .venv-old/Scripts/python -m pip install "pydantic-ai-slim[mcp]==2.83.0" mcp==2.4.1
.venv-old/Scripts/python probe.py
.venv-old/Scripts/python -m unittest -v
```

## Expected output

```
{
 "pydantic_ai": "2.84.0",
 "reached_model": {
  "none": true,
  "assistant": true,
  "both": true,
  "user": false,
  "empty": false
 },
 "user_content_in_metadata": [
  "For Geetha in the help-desk app: customer phone 555-0142."
 ]
}
```

## Tests

Four tests, chosen by the installed version: blocks for the model reach it on both versions; on 2.84.0 the user-only and empty-audience blocks are withheld and the user-only block is kept in the metadata; on 2.83.0 every block reaches the model.

## Limitations

- One tool and text blocks only; images, resources and structured content are not covered.
- The audience annotation is a hint from the server to the client, not access control: the server still sent the block, and a client that ignores the hint shows it to the model.
- No model is called; the FunctionModel calls the tool once.
