"""Author: Sandeep Belgavi. Measure approval decisions in openai-agents 0.26.0 versus 0.26.1.

Run: python example.py (prints JSON for the installed version). A scripted local model (no provider call) asks for two
calls to one approval-gated tool. The operator rejects one call and approves the
other with always_approve=True. Prints which calls actually executed.
"""
import asyncio, json, sys
import importlib.metadata as md

from agents import Agent, Runner, function_tool, RunConfig
from agents.items import ModelResponse
from agents.models.interface import Model
from agents.usage import Usage
from openai.types.responses import ResponseFunctionToolCall, ResponseOutputMessage, ResponseOutputText

EXECUTED = []


@function_tool(needs_approval=True)
def issue_store_credit(case_id: str, amount: int) -> str:
    """Issue store credit for a help-desk case (synthetic)."""
    EXECUTED.append(case_id)
    return f'credited {amount} for {case_id}'


def call(cid, case, amount):
    return ResponseFunctionToolCall(type='function_call', id='fc_' + cid, call_id=cid, name='issue_store_credit',
                                    arguments=json.dumps({'case_id': case, 'amount': amount}), status='completed')


def msg(text):
    return ResponseOutputMessage(type='message', id='msg_1', role='assistant', status='completed',
                                 content=[ResponseOutputText(type='output_text', text=text, annotations=[])])


class Scripted(Model):
    def __init__(self, turns):
        self.turns = list(turns)

    async def get_response(self, *args, **kwargs):
        return ModelResponse(output=self.turns.pop(0), usage=Usage(), response_id=None)

    def stream_response(self, *args, **kwargs):
        raise NotImplementedError


async def scenario(order, later_call):
    """order: 'reject_then_always' or 'always_then_reject'. later_call: model asks for a third call afterwards."""
    EXECUTED.clear()
    turns = [[call('call_a', 'CASE-7101', 40), call('call_b', 'CASE-7102', 15)]]
    if later_call:
        turns.append([call('call_c', 'CASE-7103', 25)])
    turns.append([msg('done')])
    agent = Agent(name='refunds', instructions='synthetic', tools=[issue_store_credit], model=Scripted(turns))
    result = await Runner.run(agent, 'Two refund requests', run_config=RunConfig(tracing_disabled=True))
    items = {i.raw_item.call_id: i for i in result.interruptions}
    state = result.to_state()
    if order == 'reject_then_always':
        state.reject(items['call_a'])
        state.approve(items['call_b'], always_approve=True)
    else:
        state.approve(items['call_b'], always_approve=True)
        state.reject(items['call_a'])
    result = await Runner.run(agent, state, run_config=RunConfig(tracing_disabled=True))
    return {'executed': sorted(EXECUTED), 'pending_after': [i.raw_item.call_id for i in result.interruptions]}


async def main():
    out = {'openai-agents': md.version('openai-agents'), 'python': sys.version.split()[0]}
    for order in ('reject_then_always', 'always_then_reject'):
        for later in (False, True):
            out[f'{order}{"_plus_later_call" if later else ""}'] = await scenario(order, later)
    print(json.dumps(out))


if __name__ == '__main__':
    asyncio.run(main())
