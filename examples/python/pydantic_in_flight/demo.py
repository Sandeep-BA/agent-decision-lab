"""What happens to background work at the end of a run. Author: Sandeep Belgavi."""
import asyncio, json, os, time
os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
from pydantic_ai import Agent, RunContext
from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart
from pydantic_ai.models.function import FunctionModel, AgentInfo

def model_fn(messages, info: AgentInfo):
    # First turn: call the tool. Later turns: answer.
    if len(messages) == 1:
        return ModelResponse(parts=[ToolCallPart(tool_name='index_case', args={'case_id': 'CASE-1042'}, tool_call_id='call-1')])
    return ModelResponse(parts=[TextPart('indexing requested')])

async def scenario(mode):
    log = {'finished': False, 'cancelled': False}
    orphan = {}
    agent = Agent(FunctionModel(model_fn))
    @agent.tool
    async def index_case(ctx: RunContext[None], case_id: str) -> str:
        async def work():
            try:
                await asyncio.sleep(0.3)
                log['finished'] = True
            except asyncio.CancelledError:
                log['cancelled'] = True
                raise
        if mode == 'plain_task':
            orphan['task'] = asyncio.create_task(work())
        else:
            ctx.in_flight.start(work, kind='background_tool', name='index', id=ctx.tool_call_id, on_end=mode)
        return 'started'
    t0 = time.perf_counter()
    result = await agent.run('index CASE-1042')
    elapsed = time.perf_counter() - t0
    state_at_return = dict(log)
    if 'task' in orphan:
        state_at_return['task_done_at_return'] = orphan['task'].done()
        await orphan['task']
    return {'mode': mode, 'output': result.output, 'elapsed_ge_0_3s': elapsed >= 0.3, 'at_return': state_at_return}

async def main():
    for m in ('plain_task', 'drain', 'cancel'):
        print(json.dumps(await scenario(m)))
    # detach is refused by start()
    agent = Agent(FunctionModel(model_fn))
    @agent.tool
    async def index_case(ctx: RunContext[None], case_id: str) -> str:
        async def work(): await asyncio.sleep(0)
        try:
            ctx.in_flight.start(work, kind='background_tool', name='x', id='a', on_end='detach')
            return 'accepted'
        except Exception as e:
            return 'refused:' + type(e).__name__
    r = await agent.run('x')
    print(json.dumps({'mode': 'start_detach', 'tool_return': [p.content for m in r.all_messages() for p in m.parts if getattr(p,'part_kind','')=='tool-return']}))
if __name__ == '__main__':
    asyncio.run(main())
