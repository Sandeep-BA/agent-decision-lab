"""What does an initial input guardrail receive in Runner.run and Runner.run_streamed?

Author: Sandeep Belgavi. Companion to *OpenAI Agents SDK 0.30: One Input Shape for Initial
Guardrails*. Offline: the guardrail runs before the model (run_in_parallel=False) and always trips,
so no model request is sent; tracing export is disabled. Usage: python probe.py measured_0.30.0.json
"""
import asyncio, json, os, sys
os.environ.setdefault('OPENAI_API_KEY', 'offline' + '-placeholder')  # never sent: no model call happens
os.environ['OPENAI_BASE_URL'] = 'http://127.0.0.1:9/v1'  # any model call would fail loudly
import agents
from agents import set_tracing_disabled
from agents import Agent, Runner, RunConfig, GuardrailFunctionOutput, input_guardrail, InputGuardrailTripwireTriggered

set_tracing_disabled(True)
seen = []


@input_guardrail(run_in_parallel=False)
async def record(ctx, agent, value):
    naive = 'REFUND-ALL' in value  # a substring check written against strings
    seen.append({'type': type(value).__name__, 'value': value if isinstance(value, str) else json.loads(json.dumps(value, default=str)), 'naive_check_hit': naive})
    return GuardrailFunctionOutput(output_info=None, tripwire_triggered=True)


agent = Agent(name='helpdesk', instructions='Answer Belgavi\'s Book Store cases.', input_guardrails=[record], model='gpt-4.1-mini')
TEXT = 'CASE-1207: please REFUND-ALL orders for Geetha'


async def one(mode, fmt):
    kwargs = {}
    if fmt != 'unset':
        kwargs['run_config'] = RunConfig(input_guardrail_input_format=None if fmt == 'None' else fmt)
    before = len(seen)
    tripped = False
    try:
        if mode == 'run':
            await Runner.run(agent, TEXT, **kwargs)
        else:
            r = Runner.run_streamed(agent, TEXT, **kwargs)
            async for _ in r.stream_events():
                pass
    except InputGuardrailTripwireTriggered:
        tripped = True
    s = seen[before] if len(seen) > before else None
    return {'mode': mode, 'format': fmt, 'tripped': tripped, 'guardrail_input_type': s and s['type'], 'naive_substring_check_hit': s and s['naive_check_hit'], 'value': s and s['value']}


async def main():
    rows = []
    fmts = ['unset'] + (['preserve', 'input_items'] if hasattr(RunConfig, '__dataclass_fields__') and 'input_guardrail_input_format' in RunConfig.__dataclass_fields__ else [])
    for fmt in fmts:
        for mode in ('run', 'run_streamed'):
            rows.append(await one(mode, fmt))
    from importlib.metadata import version
    out = {'openai_agents': version('openai-agents'), 'rows': rows}
    print(json.dumps(out, indent=1))
    if len(sys.argv) > 1:
        json.dump(out, open(sys.argv[1], 'w'), indent=1)


asyncio.run(main())
