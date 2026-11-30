# Agent Framework 1.25 Caps MCP Discovery at 100 Pages and 1,000 Items: An Endless Catalog Before and After

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Agent Framework 1.25 Caps MCP Discovery at 100 Pages and 1,000 Items: An Endless Catalog Before and After* (https://aicassindra.com/blogs/mcp/mcp_client_discovery_limits_agent_framework.html).

`bounded.py` walks a paginated MCP list method through an injected `fetch(cursor)` with five ceilings: pages, items, bytes per page, wall-clock time and repeated cursors. `live/` holds a stdio MCP server whose catalog shape is chosen on the command line (`fake_catalog_server.py`) and a probe (`discovery_probe.py`) that connects `MCPStdioTool` from agent-framework-core and records what discovery does; `recorded_agent_framework_1_24_0.json` and `recorded_agent_framework_1_25_0.json` are its outputs with mcp 2.3.0, with lock files.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
pip install -r live/requirements-live.txt && python live/discovery_probe.py 20   # optional; records agent-framework-core behaviour
```

## Expected output

`expected.json`: an endless cursor stops after page 100 with 1,000 items held; 1,000 items load and 1,001 are refused; exactly 100 pages load; a cycling cursor is refused at page 4; a 2 MB page is refused before parsing. Recorded: 1.25.0 refused the endless catalog after 100 pages, 1,001 items and 101 pages, and loaded 1,000 items and exactly 100 pages; 1.24.0 loaded everything and was still listing the endless catalog after 8,861 pages when the probe stopped it at 20 s.

## Limitations

The pager bounds discovery only. Agent Framework 1.25 applies its limits after a page is parsed, as its docstring says, so a transport-level size limit is still needed for one huge page. All data is synthetic. Views are my own and do not represent any employer, past or present.
