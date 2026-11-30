"""Record how agent-framework-core loads an MCP tool catalog of a given shape. Author: Sandeep Belgavi.
No model is called. The client only connects, lists tools and closes. An outer wall-clock limit stops runaway discovery."""
import asyncio, json, os, sys, tempfile, time
from importlib.metadata import version
from agent_framework import MCPStdioTool

HERE = os.path.dirname(os.path.abspath(__file__))
SHAPES = [('endless', 0, 10), ('finite', 1, 1000), ('finite', 1, 1001), ('finite', 100, 1), ('finite', 101, 1)]
OUTER_LIMIT_S = float(sys.argv[1]) if len(sys.argv) > 1 else 20.0


async def one(mode, pages, per_page):
    fd, counter = tempfile.mkstemp(suffix='.txt'); os.close(fd)
    tool = MCPStdioTool(name='catalog', command=sys.executable, args=[os.path.join(HERE, 'fake_catalog_server.py'), mode, str(pages), str(per_page), counter], load_prompts=False)
    started = time.monotonic(); outcome = None
    try:
        await asyncio.wait_for(tool.connect(), OUTER_LIMIT_S)
        outcome = {'result': 'loaded', 'tools': len(tool.functions)}
    except asyncio.TimeoutError:
        outcome = {'result': f'still listing when the probe stopped it after {OUTER_LIMIT_S:g} s'}
    except Exception as e:  # record the framework's own message
        msg = str(e)
        inner = getattr(e, 'inner_exception', None) or e.__cause__
        outcome = {'result': 'error', 'type': type(e).__name__, 'message': msg[:300], 'inner': (type(inner).__name__ + ': ' + str(inner)[:300]) if inner else None}
    finally:
        try:
            await asyncio.wait_for(tool.close(), 10)
        except Exception:
            pass
    with open(counter, encoding='utf-8') as f:
        served = sum(1 for _ in f)
    os.remove(counter)
    outcome.update({'pages_served': served, 'seconds': round(time.monotonic() - started, 1)})
    return outcome


async def main():
    out = {'agent_framework_core': version('agent-framework-core'), 'mcp': version('mcp'), 'shapes': {}}
    for mode, pages, per_page in SHAPES:
        key = f'{mode} pages={pages or "inf"} per_page={per_page}'
        out['shapes'][key] = await one(mode, pages, per_page)
    print(json.dumps(out, indent=1))

asyncio.run(main())
