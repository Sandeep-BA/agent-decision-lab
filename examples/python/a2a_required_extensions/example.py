"""Author: Sandeep Belgavi.

a2a-sdk 1.3.1 versus 1.4.0: does a request that leaves out a required extension reach the agent's
executor? Builds an agent card for a returns desk with one required extension, a
DefaultRequestHandlerV2 with an in-memory task store, and an executor that records whether it
ran. Each request declares a different set of extension URIs through the server call context,
which is where the HTTP transports put the parsed A2A-Extensions header. In process only: no
network and no model.

`missing_required` is an application-level check with the same rule (exact URI comparison) for
servers that cannot upgrade yet.
"""
import asyncio
import importlib.metadata as md
import inspect
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
EXT = "https://example.com/ext/return-window/v1"
DECLARED = {"none": [], "exact URI": [EXT], "trailing slash": [EXT + "/"]}


def missing_required(card_extensions, requested):
    """URIs the card marks required that the request did not declare. Compared exactly."""
    return [e["uri"] for e in card_extensions if e.get("required") and e["uri"] not in set(requested)]


async def probe():
    from a2a.server.agent_execution import AgentExecutor
    from a2a.server.context import ServerCallContext
    from a2a.server.request_handlers import DefaultRequestHandlerV2
    from a2a.server.tasks import InMemoryTaskStore
    from a2a.types import (AgentCapabilities, AgentCard, AgentExtension, AgentInterface, AgentSkill, Message, Part, Role,
                           SendMessageRequest)

    ran = []

    class ReturnsDesk(AgentExecutor):
        async def execute(self, context, event_queue):
            ran.append(True)
            await event_queue.enqueue_event(Message(
                message_id="reply-1", role=Role.ROLE_AGENT, parts=[Part(text="CASE-1042: return accepted")],
                context_id=context.context_id or "", task_id=context.task_id or ""))

        async def cancel(self, context, event_queue):
            return None

    card = AgentCard(
        name="Returns desk", description="Book store returns (synthetic)", version="1.0.0",
        supported_interfaces=[AgentInterface(url="http://127.0.0.1:9/a2a", protocol_binding="JSONRPC", protocol_version="1.0")],  # never contacted
        default_input_modes=["text/plain"], default_output_modes=["text/plain"],
        skills=[AgentSkill(id="returns", name="Returns", description="Decide a book return", tags=["returns"])],
        capabilities=AgentCapabilities(extensions=[AgentExtension(uri=EXT, required=True, description="return window terms")]))
    has_option = "validate_required_extensions" in inspect.signature(DefaultRequestHandlerV2.__init__).parameters
    rows = []
    for option in ("not set", False, True):
        for label, requested in DECLARED.items():
            kwargs = dict(agent_executor=ReturnsDesk(), task_store=InMemoryTaskStore(), agent_card=card)
            if option != "not set":
                kwargs["validate_required_extensions"] = option
            row = {"option": option, "declared": label}
            try:
                handler = DefaultRequestHandlerV2(**kwargs)
            except TypeError:
                rows.append({**row, "outcome": "option not accepted by this version"})
                continue
            ran.clear()
            request = SendMessageRequest(message=Message(message_id="m-1", role=Role.ROLE_USER, parts=[Part(text="Return order 7781")]))
            try:
                await handler.on_message_send(request, ServerCallContext(requested_extensions=set(requested)))
                outcome = "executor ran"
            except Exception as e:  # the outcome we record, not swallowed: it is the result under test
                outcome = f"rejected: {type(e).__name__}"
            rows.append({**row, "outcome": outcome, "executor_ran": bool(ran)})
    return {"a2a-sdk": md.version("a2a-sdk"), "has_option": has_option, "rows": rows}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    out = asyncio.run(probe())
    text = json.dumps(out, indent=2) + "\n"
    if "--write" in argv:
        (HERE / f"expected-{out['a2a-sdk']}.json").write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
