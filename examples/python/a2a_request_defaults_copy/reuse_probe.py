"""Reuse one SendMessageRequest across two a2a-python clients and record what each sends.

Author: Sandeep Belgavi. Companion to "a2a-python 1.4.1: send_message No Longer Writes
Client Defaults Into Your Request" on aicassindra.com.

Two BaseClient instances share a fake transport that records every request it is
handed. The returns-desk client polls (return_immediately) and accepts text/plain;
the order-status client blocks and accepts application/json. The same request object
is sent through both, then through the first client again. No network is used.

Usage: python reuse_probe.py   (inside a venv with a2a-sdk installed)
"""
from __future__ import annotations

import asyncio
import importlib.metadata
import json
import sys
from unittest.mock import AsyncMock

from a2a.client.base_client import BaseClient
from a2a.client.client import ClientConfig
from a2a.types.a2a_pb2 import (
    AgentCapabilities,
    AgentCard,
    Message,
    Part,
    Role,
    SendMessageRequest,
    SendMessageResponse,
)


def card() -> AgentCard:
    return AgentCard(name="Belgavi's Book Store help desk", description="synthetic",
                     version="1.0", capabilities=AgentCapabilities(streaming=False))


async def main() -> dict:
    transport = AsyncMock()
    reply = Message(message_id="reply-1", role=Role.ROLE_AGENT, parts=[Part(text="noted")])
    transport.send_message.return_value = SendMessageResponse(message=reply)
    clients = {
        "returns-desk (polling, text/plain)": BaseClient(card=card(), config=ClientConfig(
            streaming=False, polling=True, accepted_output_modes=["text/plain"]), transport=transport, interceptors=[]),
        "order-status (blocking, application/json)": BaseClient(card=card(), config=ClientConfig(
            streaming=False, polling=False, accepted_output_modes=["application/json"]), transport=transport, interceptors=[]),
    }
    request = SendMessageRequest(message=Message(message_id="CASE-7310-1", role=Role.ROLE_USER,
                                                 parts=[Part(text="Where is order 7310?")]))
    order = list(clients) + [list(clients)[0]]
    rows = []
    for name in order:
        async for _ in clients[name].send_message(request):
            pass
        sent = transport.send_message.await_args_list[-1].args[0]
        rows.append({
            "client": name,
            "sent_return_immediately": sent.configuration.return_immediately,
            "sent_accepted_output_modes": list(sent.configuration.accepted_output_modes),
            "caller_request_has_configuration_after": request.HasField("configuration"),
            "caller_request_is_object_sent": sent is request,
        })
    return {"a2a_sdk": importlib.metadata.version("a2a-sdk"), "protobuf": importlib.metadata.version("protobuf"),
            "python": sys.version.split()[0], "calls": rows}


if __name__ == "__main__":
    result = asyncio.run(main())
    print(json.dumps(result, indent=1))
