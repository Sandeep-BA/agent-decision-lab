"""Does each deny rule ever fire? Run every rule against a call it must stop.

Author: Sandeep Belgavi. Uses a scripted FunctionModel: no provider is contacted.
usage: python rules_check.py
"""
from __future__ import annotations

import os
os.environ.setdefault('PYDANTIC_AI_NO_BANNER', '1')
os.environ.setdefault('PYDANTIC_AI_NO_VERSION_CHECK', '1')

import asyncio
from importlib.metadata import version

from pydantic_ai import Agent
from pydantic_ai.exceptions import UserError
from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart
from pydantic_ai.models.function import FunctionModel
from pydantic_ai_harness.permissions import PermissionRule, Permissions

READ = ('read_case_file', {'path': 'private/CASE-9421.txt'})
REFUND = ('refund_order', {'order_id': 'ORD-7001', 'copies': 40})

# name, rule, the call the rule is meant to stop
RULES = [
    ('right name', PermissionRule('deny', tools=['read_case_file'], args={'path': 'private/**'}), READ),
    ('misspelled name', PermissionRule('deny', tools=['read_case_file'], args={'file_path': 'private/**'}), READ),
    ('integer argument', PermissionRule('deny', tools=['refund_order'], args={'copies': '40'}), REFUND),
    ('misspelled, all tools', PermissionRule('deny', tools='all', args={'file_path': 'private/**'}), READ),
    ('two tools, one has it', PermissionRule('deny', tools=['read_case_file', 'refund_order'], args={'path': 'ORD-*'}), REFUND),
    ('misspelled tool', PermissionRule('deny', tools=['read_casefile'], args={'path': 'private/**'}), READ),
]


def build(rule: PermissionRule, call: tuple[str, dict]) -> tuple[Agent, list]:
    ran: list[str] = []

    def script(messages, info):
        if len(messages) == 1:
            return ModelResponse(parts=[ToolCallPart(call[0], call[1])])
        return ModelResponse(parts=[TextPart('done')])

    agent = Agent(FunctionModel(script), capabilities=[Permissions(rules=[rule])])

    @agent.tool_plain
    def read_case_file(path: str) -> str:
        """Read a help-desk case file."""
        ran.append(path)
        return 'case text'

    @agent.tool_plain
    def refund_order(order_id: str, copies: int) -> str:
        """Refund copies of a book order."""
        ran.append(order_id)
        return 'refunded'

    return agent, ran


async def outcome(rule: PermissionRule, call: tuple[str, dict]) -> str:
    agent, ran = build(rule, call)
    try:
        await agent.run('go')
    except UserError as e:
        return 'UserError before any call'
    return 'TOOL RAN' if ran else 'denied'


async def main() -> None:
    print('pydantic-ai-slim', version('pydantic-ai-slim'), ' pydantic-ai-harness', version('pydantic-ai-harness'))
    for name, rule, call in RULES:
        print(f'{name:<23} {await outcome(rule, call)}')


if __name__ == '__main__':
    asyncio.run(main())
