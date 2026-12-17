"""Load legacy lc:1 envelopes from a 'json' checkpoint row with JsonPlusSerializer. Author: Sandeep Belgavi.
Synthetic payloads only; the environment variable is a fake value set by this script."""
import json, logging, os
import importlib.metadata as md
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

logging.basicConfig(level=logging.ERROR)
os.environ['BOOKSTORE_PROBE_VAR'] = '-'.join(['probe', 'placeholder'])  # built at run time, not a credential
rows = {
    'message': {'lc': 1, 'type': 'constructor', 'id': ['langchain', 'schema', 'messages', 'HumanMessage'], 'kwargs': {'content': 'Where is order 1042?'}},
    'agent_action': {'lc': 1, 'type': 'constructor', 'id': ['langchain', 'schema', 'agent', 'AgentAction'], 'kwargs': {'tool': 'refund', 'tool_input': {'order': 1042}, 'log': ''}},
    'prompt_template': {'lc': 1, 'type': 'constructor', 'id': ['langchain', 'prompts', 'prompt', 'PromptTemplate'], 'kwargs': {'template': 'Case {case}', 'input_variables': ['case']}},
    'secret': {'lc': 1, 'type': 'secret', 'id': ['BOOKSTORE_PROBE_VAR']},
}
out = {'langgraph-checkpoint': md.version('langgraph-checkpoint'), 'langchain-core': md.version('langchain-core')}
for mode, kw in (('no_allowlist', {}), ('allow_agent_action', {'allowed_json_modules': [('langchain_core', 'agents', 'AgentAction')]})):
    s = JsonPlusSerializer(**kw)
    res = {}
    for name, env in rows.items():
        try:
            v = s.loads_typed(('json', json.dumps({'state': env}).encode()))['state']
            res[name] = type(v).__name__ if not isinstance(v, (dict, str)) else ('raw envelope' if isinstance(v, dict) else ('env value' if v == os.environ['BOOKSTORE_PROBE_VAR'] else repr(v)[:40]))
        except Exception as e:
            res[name] = 'error ' + type(e).__name__ + ': ' + str(e).splitlines()[0][:90]
    out[mode] = res
print(json.dumps(out, indent=1))
