"""Pydantic AI 2.78 Reserves Time for an Incomplete Final Answer. Author: Sandeep Belgavi. Synthetic inputs only."""
import asyncio, json, importlib.metadata as metadata
from pydantic_ai import Agent
from pydantic_ai.models.function import FunctionModel
from pydantic_ai.messages import ModelResponse,TextPart,ToolCallPart
from pydantic_ai.exceptions import RunTimedOut
from pydantic_ai_harness import WrapUpAtLimits,wrapped_up_by

async def case(margin):
    calls=[]
    async def model(messages,info):
        await asyncio.sleep(.03)
        choice=(info.model_settings or {}).get('tool_choice')
        if choice=='none' or (choice is not None and not isinstance(choice,str)):
            return ModelResponse(parts=[TextPart('Observed '+','.join(calls))])
        return ModelResponse(parts=[ToolCallPart('inspect_artifact',{'artifact_id':'A-'+str(len(calls)+1)})])
    agent=Agent(FunctionModel(model),capabilities=[WrapUpAtLimits(timeout_margin=margin)])
    @agent.tool_plain
    async def inspect_artifact(artifact_id:str)->str:
        await asyncio.sleep(.12);calls.append(artifact_id);return 'synthetic diagnostic'
    try:
        result=await agent.run('Inspect synthetic artifacts until the deadline.',timeout=.8)
        return {'outcome':'answer','reason':wrapped_up_by(result.new_messages()),'observed':calls}
    except RunTimedOut:return {'outcome':'timeout','observed':calls}
async def both():
    graceful=await case(.1);hard=await case(None)
    assert graceful['outcome']=='answer' and graceful['reason']=='timeout'
    assert hard['outcome']=='timeout' and graceful['observed']
    return {'tested':True,'version':metadata.version('pydantic-ai-slim'),'harness':metadata.version('pydantic-ai-harness'),'graceful':graceful,'disabled':hard}
def run():return asyncio.run(both())

if __name__=='__main__':print(json.dumps(run(),indent=2))
