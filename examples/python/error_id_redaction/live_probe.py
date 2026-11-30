"""Live probe: what an ADK /trigger/pubsub caller sees when the agent raises. Author: Sandeep Belgavi.

Run inside a venv with google-adk at the parent commit (656696c) or at the fix (d61f428):
    python adk_trigger_probe.py > recorded_<label>.json
No model is called: the agent is a BaseAgent subclass that raises before any model call.
"""
from __future__ import annotations

import base64, io, json, logging, os, sys
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.testclient import TestClient
from google.adk.agents.base_agent import BaseAgent
from google.adk.cli.trigger_routes import TriggerRouter
from google.adk.runners import Runner
from google.adk.sessions.in_memory_session_service import InMemorySessionService

SECRET_PATH = 'C:/srv/bookstore/returns-agent/config/refund-gateway.json'


class FailingAgent(BaseAgent):
    async def _run_async_impl(self, ctx) -> AsyncGenerator:
        raise FileNotFoundError(2, 'No such file or directory', SECRET_PATH)
        yield  # pragma: no cover


class FakeServer:
    """The two members TriggerRouter uses: get_runner_async and session_service."""

    def __init__(self):
        self.session_service = InMemorySessionService()
        self.agent = FailingAgent(name='returns_helpdesk')

    async def get_runner_async(self, app_name):
        return Runner(app_name=app_name, agent=self.agent, session_service=self.session_service)


def main():
    log = io.StringIO()
    handler = logging.StreamHandler(log)
    handler.setFormatter(logging.Formatter('%(levelname)s %(message)s'))
    logging.getLogger('google_adk').addHandler(handler)
    logging.getLogger('google_adk').setLevel(logging.ERROR)
    app = FastAPI()
    TriggerRouter(FakeServer(), trigger_sources=['pubsub'], max_retries=0).register(app)
    client = TestClient(app, raise_server_exceptions=False)
    good = base64.b64encode(json.dumps({'case': 'CASE-4107', 'order': 'BK-2291'}).encode()).decode()
    out = {'adk_commit': os.environ.get('ADK_COMMIT', 'unknown'), 'debug_errors_env': os.environ.get('ADK_DEBUG_ERRORS', ''), 'requests': []}
    for label, data in (('agent_raises', good), ('bad_base64', 'not*base64')):
        r = client.post('/apps/returns_helpdesk/trigger/pubsub',
                        json={'message': {'data': data, 'messageId': 'm-' + label, 'attributes': {}}, 'subscription': 'projects/p/subscriptions/returns'})
        detail = r.json().get('detail')
        out['requests'].append({'case': label, 'status': r.status_code, 'detail': detail,
                                'path_in_response': SECRET_PATH in json.dumps(r.json())})
    text = log.getvalue()
    out['log_has_path'] = SECRET_PATH in text
    out['log_error_ids'] = sorted(set(part.split(']')[0] for part in text.split('[error_id=')[1:]))
    out['log_first_lines'] = [l for l in text.splitlines() if l.startswith('ERROR')][:4]
    json.dump(out, sys.stdout, indent=2)
    print()


if __name__ == '__main__':
    main()
