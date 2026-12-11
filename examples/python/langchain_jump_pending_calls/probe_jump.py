"""Original probe: HumanInTheLoopMiddleware rejects a refund tool call while another after_model
middleware returns jump_to="tools". Run on LangChain 1.5.3 and 1.6.0. Author: Sandeep Belgavi.
The chat model is a local scripted fake; no provider is called."""
import importlib.metadata as md, json, sys
from typing import Any
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from langchain.agents import create_agent
from langchain.agents.middleware import AgentMiddleware, HumanInTheLoopMiddleware, hook_config

class ScriptedModel(BaseChatModel):
    script: list = []
    calls: int = 0
    def bind_tools(self, tools, **kw):
        return self
    @property
    def _llm_type(self):
        return "scripted"
    def _generate(self, messages, stop=None, run_manager=None, **kw):
        msg = self.script[min(self.calls, len(self.script) - 1)]
        self.calls += 1
        return ChatResult(generations=[ChatGeneration(message=msg)])

ran = []
@tool
def issue_refund(case_id: str, amount: int) -> str:
    """Issue a refund for a help-desk case."""
    ran.append(("issue_refund", case_id, amount))
    return f"refunded {amount} on {case_id}"
@tool
def lookup_order(case_id: str) -> str:
    """Look up the order behind a case."""
    ran.append(("lookup_order", case_id))
    return "order BK-2207, 2 books"

class AuditJump(AgentMiddleware):
    """A logging/guardrail hook that sends the run straight to tools, as the docs allow."""
    @hook_config(can_jump_to=["tools"])
    def after_model(self, state, runtime) -> dict[str, Any] | None:
        last_ai = next((m for m in reversed(state["messages"]) if isinstance(m, AIMessage)), None)
        return {"jump_to": "tools"} if last_ai is not None and last_ai.tool_calls else None

def run(order: str):
    ran.clear()
    model = ScriptedModel(script=[
        AIMessage(content="", tool_calls=[
            {"name": "lookup_order", "args": {"case_id": "CASE-4471"}, "id": "c1", "type": "tool_call"},
            {"name": "issue_refund", "args": {"case_id": "CASE-4471", "amount": 900}, "id": "c2", "type": "tool_call"}]),
        AIMessage(content="Done: the refund was rejected by Geetha; order details sent."),
    ])
    hitl = HumanInTheLoopMiddleware(interrupt_on={"issue_refund": True, "lookup_order": False})
    mw = [hitl, AuditJump()] if order == "hitl_first" else [AuditJump(), hitl]
    agent = create_agent(model=model, tools=[lookup_order, issue_refund], middleware=mw, checkpointer=InMemorySaver())
    cfg = {"configurable": {"thread_id": "CASE-4471-" + order}}
    first = agent.invoke({"messages": [HumanMessage("Refund CASE-4471 in full")]}, cfg)
    interrupted = "__interrupt__" in first
    final = agent.invoke(Command(resume={"decisions": [{"type": "reject", "message": "Refund over the 500 limit; Geetha rejected it."}]}), cfg) if interrupted else first
    tool_msgs = [(m.tool_call_id, m.content[:60]) for m in final["messages"] if isinstance(m, ToolMessage)]
    return {"middleware_order": order, "interrupted": interrupted, "tools_executed": ran[:],
            "rejected_refund_executed": any(r[0] == "issue_refund" for r in ran), "tool_messages": tool_msgs}

out = {"langchain": md.version("langchain"), "langgraph": md.version("langgraph"), "runs": []}
for order in ("hitl_first", "jumper_first"):
    try:
        out["runs"].append(run(order))
    except Exception as e:
        out["runs"].append({"middleware_order": order, "error": f"{type(e).__name__}: {str(e)[:200]}"})
print(json.dumps(out, indent=1))
