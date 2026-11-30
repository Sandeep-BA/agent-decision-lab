"""One parser for the live path and the replay path of a durable agent step. Author: Sandeep Belgavi.

A tiny stand-in for a workflow engine, not ADK code. A schema-typed model step stores its
result in a session store, pauses for human approval, and on resume replays the stored
result instead of calling the model again. Two storage shapes exist, as in ADK Python before
and after 2.11.0: "message_only" (raw model text, written by the old version) and "parsed"
(the validated dict, written by the new version).

`resume(..., replay_parser=...)` shows the failure when the replay path parses differently
from the live path, and the fix: both call `parse_schema_reply`.
"""
import json, re

FENCE_LANG = re.compile(r'^[A-Za-z0-9_]*[ \t]*\n?')


def strip_fence(text):
    """Remove one Markdown code fence around the whole payload. Linear time, no backtracking regex."""
    s = text.strip()
    if len(s) >= 6 and s.startswith('```') and s.endswith('```'):
        return FENCE_LANG.sub('', s[3:-3], count=1).strip()
    return text


def validate_digest(obj):
    if not isinstance(obj, dict) or not isinstance(obj.get('title'), str) or not isinstance(obj.get('bullets'), list):
        raise ValueError(f'reply does not match the Digest schema: {obj!r}')
    return {'title': obj['title'], 'bullets': [str(b) for b in obj['bullets']]}


def parse_schema_reply(text):
    """The single parser. Live and replay must both call this."""
    return validate_digest(json.loads(strip_fence(text)))


def parse_without_fence(text):
    """The old replay path: same schema, but no fence handling."""
    return validate_digest(json.loads(text))


def live_step(model_reply, storage_shape):
    parsed = parse_schema_reply(model_reply)
    if storage_shape == 'message_only':
        return {'shape': 'message_only', 'content': model_reply, 'output': None}
    if storage_shape == 'parsed':
        return {'shape': 'parsed', 'content': model_reply, 'output': parsed}
    raise ValueError(storage_shape)


def resume(stored, replay_parser=parse_schema_reply):
    """Rebuild the step output from the store; never call the model again."""
    if stored['output'] is not None:
        return stored['output']
    return replay_parser(stored['content'])


REPLIES = {
    'fenced': '```json\n{"title": "Weekly returns", "bullets": ["CASE-4410 refunded"]}\n```',
    'plain': '{"title": "Weekly returns", "bullets": ["CASE-4410 refunded"]}',
    'fenced-no-lang': '```\n{"title": "Weekly returns", "bullets": []}\n```',
}


def matrix():
    """Every reply x storage shape x replay parser: does resume reproduce the live output?"""
    out = []
    for name, reply in REPLIES.items():
        live = parse_schema_reply(reply)
        for shape in ('message_only', 'parsed'):
            stored = live_step(reply, shape)
            for parser in (parse_without_fence, parse_schema_reply):
                try:
                    ok = resume(stored, parser) == live
                    result = 'same as live' if ok else 'DIFFERENT'
                except (ValueError, json.JSONDecodeError) as e:
                    result = 'resume fails: ' + type(e).__name__
                out.append({'reply': name, 'stored_as': shape, 'replay_parser': parser.__name__, 'result': result})
    return out


if __name__ == '__main__':
    for row in matrix():
        print(f'{row["reply"]:<15} {row["stored_as"]:<13} {row["replay_parser"]:<20} {row["result"]}')
