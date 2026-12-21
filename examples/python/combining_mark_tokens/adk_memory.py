"""Search the same notes with ADK Python's InMemoryMemoryService. Author: Sandeep Belgavi.

Stores each note as one user event of one session and prints which cases search_memory returns
for each query. No model, network or credentials are used. Run once per installed google-adk version.
"""
import asyncio
from importlib.metadata import version

from google.adk.events.event import Event
from google.adk.memory.in_memory_memory_service import InMemoryMemoryService
from google.adk.sessions.session import Session
from google.genai import types

from tokens import NOTES, QUERIES


async def run():
    service = InMemoryMemoryService()
    for case, text in NOTES.items():
        event = Event(author="user", invocation_id=case, content=types.Content(role="user", parts=[types.Part(text=f"{case} {text}")]))
        await service.add_session_to_memory(Session(app_name="bookstore", user_id="desk", id=case, events=[event]))
    out = {}
    for q in QUERIES:
        r = await service.search_memory(app_name="bookstore", user_id="desk", query=q)
        out[q] = sorted({m.content.parts[0].text.split()[0] for m in r.memories})
    return out


def main():
    print("google-adk", version("google-adk"))
    for q, cases in asyncio.run(run()).items():
        print(f"  {q:<10} {', '.join(cases)}")


if __name__ == "__main__":
    main()
