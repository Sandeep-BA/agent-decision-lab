"""Does a compaction wrapper send items that the store has already evicted? Author: Sandeep Belgavi.

The store keeps only the last KEEP items. The model and the client are stand-ins that record requests; no OpenAI call is made.
Two paths are tested: a direct run_compaction() call, and automatic compaction after Runner.run().
"""
import asyncio
import json
import logging
import sys
from importlib.metadata import version
from types import SimpleNamespace

from agents import Agent, ModelResponse, RunConfig, Runner, Usage
from agents.memory import SessionABC
from agents.memory.openai_responses_compaction_session import OpenAIResponsesCompactionSession
from agents.models.interface import Model
from openai.types.responses import ResponseOutputMessage, ResponseOutputText

KEEP = 4


class TrimmedStore(SessionABC):
    """A session store with a retention rule: older items are deleted on every append (keep=0 keeps all)."""

    session_settings = None

    def __init__(self, keep=KEEP):
        self.session_id, self.keep, self.items = "CASE-5301", keep, []

    async def get_items(self, limit=None):
        return list(self.items if limit is None else self.items[-limit:] if limit else [])

    async def add_items(self, items):
        self.items.extend(items)
        if self.keep:
            del self.items[:-self.keep]

    async def pop_item(self):
        return self.items.pop() if self.items else None

    async def clear_session(self):
        self.items = []


class MaskingStore(TrimmedStore):
    """A store that masks a word in answers before it saves them, as a rule about personal data would."""

    async def add_items(self, items):
        await super().add_items([{**i, "content": i["content"].replace("answer", "[masked]")} if i.get("role") == "assistant" else i for i in items])


class RecordingClient:
    """Stands in for the OpenAI client. Records each compact request and returns one compaction item."""

    def __init__(self):
        self.requests = []
        self.responses = SimpleNamespace(compact=self.compact)

    def with_options(self, **_):
        return self

    async def compact(self, **kw):
        self.requests.append(kw)
        return SimpleNamespace(id="cmp_1", usage=None, output=[{"type": "compaction", "id": "cmp_1", "encrypted_content": "opaque"}])


class ScriptedModel(Model):
    """Answers with a numbered text and never leaves the process."""

    def __init__(self):
        self.n = 0

    async def get_response(self, *args, **kwargs):
        self.n += 1
        text = ResponseOutputText(text=f"answer {self.n}", type="output_text", annotations=[])
        msg = ResponseOutputMessage(id=f"msg_{self.n}", type="message", role="assistant", status="completed", content=[text])
        return ModelResponse(output=[msg], usage=Usage(), response_id=f"resp_{self.n}")

    def stream_response(self, *args, **kwargs):
        raise NotImplementedError


def text_of(item):
    c = item.get("content")
    return c if isinstance(c, str) else c[0]["text"] if c else item.get("type")


def wrap(store, client, mode, trigger):
    return OpenAIResponsesCompactionSession("CASE-5301", store, client=client, compaction_mode=mode, should_trigger_compaction=trigger)


def report(client, in_store, store):
    if not client.requests:
        return {"compact requests": 0, "store before": in_store}
    r = client.requests[-1]
    sent = [text_of(i) for i in r["input"]] if isinstance(r.get("input"), list) else None
    return {"compact requests": len(client.requests), "store before": in_store, "sent items": sent, "previous_response_id": r.get("previous_response_id") if isinstance(r.get("previous_response_id"), str) else None,
            "evicted items sent": [c for c in sent or [] if c not in in_store], "store after": [text_of(i) for i in store.items]}


async def direct(keep, mode="input", kind=TrimmedStore, new_wrapper=False):
    """The application calls run_compaction() itself. The decision hook looked once at an early turn."""
    store, client, ready = kind(keep), RecordingClient(), {"go": False}
    session = wrap(store, client, mode, lambda ctx: ready["go"])
    for n in (1, 2, 3, 4):
        await session.add_items([{"role": "user", "content": f"question {n}"}, {"role": "assistant", "content": f"answer {n}"}])
        if n == 1:
            await session.run_compaction({"response_id": "resp_1"} if mode != "input" else None)
    in_store = [text_of(i) for i in store.items]
    ready["go"] = True
    if new_wrapper:
        session = wrap(store, client, mode, lambda ctx: True)
    await session.run_compaction({"response_id": "resp_4"} if mode != "input" else None)
    return report(client, in_store, store)


async def automatic(keep):
    """Runner.run() stores each turn and asks the wrapper to compact afterwards."""
    store, client, ready = TrimmedStore(keep), RecordingClient(), {"go": False}
    session = wrap(store, client, "input", lambda ctx: ready["go"])
    agent = Agent(name="help desk", model=ScriptedModel())
    in_store = None
    for n in (1, 2, 3, 4):
        ready["go"] = n == 4
        if n == 4:
            original = client.compact

            async def snapshot(**kw):
                nonlocal in_store
                in_store = [text_of(i) for i in store.items]
                return await original(**kw)
            client.responses.compact = snapshot
        await Runner.run(agent, f"question {n}", session=session, run_config=RunConfig(tracing_disabled=True))
    return report(client, in_store or [text_of(i) for i in store.items], store)


async def main():
    out = {"openai-agents": version("openai-agents"), "python": sys.version.split()[0],
           "direct call, store keeps 4": await direct(4), "direct call, store keeps all": await direct(0),
           "direct call with previous_response_id, store keeps 4": await direct(4, "previous_response_id"),
           "direct call from a new wrapper, store keeps 4": await direct(4, new_wrapper=True),
           "direct call, store masks answers": await direct(4, kind=MaskingStore),
           "direct call from a new wrapper, store masks answers": await direct(4, kind=MaskingStore, new_wrapper=True),
           "automatic after Runner.run, store keeps 4": await automatic(4), "automatic after Runner.run, store keeps all": await automatic(0)}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    asyncio.run(main())
