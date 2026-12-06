"""Probe: forced tool_choice with and without reset in openai-agents 0.26.2.
Author: Sandeep Belgavi. Offline: a scripted Model obeys tool_choice; no provider is called."""
import asyncio, json, sys
from agents import Agent, Runner, ModelSettings, function_tool, Usage
from agents.items import ModelResponse
from agents.models.interface import Model
from agents.exceptions import MaxTurnsExceeded
from openai.types.responses import ResponseFunctionToolCall, ResponseOutputMessage, ResponseOutputText

seen = []

class ObedientModel(Model):
    """Calls a tool whenever tool_choice demands one; otherwise answers."""
    async def get_response(self, system_instructions, input, model_settings, tools, output_schema, handoffs, tracing, *, previous_response_id=None, conversation_id=None, prompt=None):
        seen.append(model_settings.tool_choice)
        n = len(seen)
        if model_settings.tool_choice in ("required", "lookup_return"):
            out = [ResponseFunctionToolCall(type="function_call", id=f"fc_{n}", call_id=f"call_{n}", name="lookup_return", arguments=json.dumps({"case_id": "CASE-5120"}), status="completed")]
        else:
            out = [ResponseOutputMessage(type="message", id=f"msg_{n}", role="assistant", status="completed",
                   content=[ResponseOutputText(type="output_text", text="Return for CASE-5120 is approved.", annotations=[])])]
        return ModelResponse(output=out, usage=Usage(), response_id=None)
    def stream_response(self, *a, **k):
        raise NotImplementedError

@function_tool
def lookup_return(case_id: str) -> str:
    """Look up a book return case."""
    return "approved"

async def run(reset, choice):
    seen.clear()
    agent = Agent(name="desk", instructions="Answer return questions.", tools=[lookup_return], model=ObedientModel(),
                  model_settings=ModelSettings(tool_choice=choice), reset_tool_choice=reset)
    try:
        r = await Runner.run(agent, "Is CASE-5120 approved?", max_turns=6)
        return {"reset": reset, "tool_choice": choice, "result": r.final_output, "model_calls": len(seen), "choices_sent": list(seen)}
    except MaxTurnsExceeded as e:
        return {"reset": reset, "tool_choice": choice, "result": "MaxTurnsExceeded", "model_calls": len(seen), "choices_sent": list(seen)}

async def main():
    for reset in (True, False):
        for choice in ("required", "lookup_return"):
            print(json.dumps(await run(reset, choice)))

asyncio.run(main())
