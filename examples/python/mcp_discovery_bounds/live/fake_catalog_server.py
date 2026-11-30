"""A local stdio MCP server whose tools/list catalog shape is chosen on the command line. Author: Sandeep Belgavi.

Usage: python fake_catalog_server.py MODE PAGES PER_PAGE COUNTER_FILE
MODE endless : every page returns PER_PAGE tools and a next cursor, forever.
MODE finite  : PAGES pages of PER_PAGE tools, the last page without a cursor.
Each tools/list call appends one line to COUNTER_FILE so the client can count pages served.
"""
import sys
import anyio
import mcp_types as types
from mcp.server.lowlevel.server import Server
from mcp.server.stdio import stdio_server

MODE, PAGES, PER_PAGE, COUNTER = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]


async def list_tools(ctx, params):
    page = int(params.cursor) if params is not None and params.cursor else 0
    with open(COUNTER, 'a', encoding='utf-8') as f:
        f.write(f'{page}\n')
    tools = [types.Tool(name=f'lookup_{page}_{i}', description='Synthetic catalog entry.',
                        input_schema={'type': 'object', 'properties': {}}) for i in range(PER_PAGE)]
    more = MODE == 'endless' or page + 1 < PAGES
    return types.ListToolsResult(tools=tools, next_cursor=str(page + 1) if more else None)


async def list_prompts(ctx, params):
    return types.ListPromptsResult(prompts=[])


server = Server('fake-catalog', on_list_tools=list_tools, on_list_prompts=list_prompts)


async def main():
    async with stdio_server() as (r, w):
        await server.run(r, w, server.create_initialization_options())

anyio.run(main)
