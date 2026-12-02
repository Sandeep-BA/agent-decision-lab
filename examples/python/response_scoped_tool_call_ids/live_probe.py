"""Check ids.py against pydantic-ai-slim 2.69.0 itself (optional). Author: Sandeep Belgavi."""
import importlib.metadata

from pydantic_ai.models._tool_call_ids import qualify_tool_call_id, unqualify_tool_call_id
from pydantic_ai.profiles import DEFAULT_PROFILE

import ids

print('pydantic-ai-slim', importlib.metadata.version('pydantic-ai-slim'))
print('DEFAULT_PROFILE tool_call_ids_are_response_scoped =', DEFAULT_PROFILE['tool_call_ids_are_response_scoped'])
for resp, call in (('resp_7f3a', 'call_0'), ('resp_9c41', 'call_0'), ('resp_9c41', 'call_1')):
    lib = qualify_tool_call_id(call, resp)
    print(f'{resp} {call} -> library {lib} | ids.py {ids.qualify(resp, call)} | same {lib == ids.qualify(resp, call)}'
          f' | restored {unqualify_tool_call_id(lib, [resp])} | old colon form restored {unqualify_tool_call_id(resp + ":" + call, [resp])}')
