"""Probe which chat-completions parameters an OpenAI-compatible server honours. Author: Sandeep Belgavi.

Each probe sends one request whose response would visibly differ if the
parameter were honoured, and returns a verdict: honoured, ignored, rejected or
inconclusive. `post` is injected, so tests run against fake servers offline.
"""
import json, urllib.error, urllib.request

LOOKUP_CASE_TOOL = {"type": "function", "function": {"name": "lookup_case", "description": "Look up a help-desk case by id",
                    "parameters": {"type": "object", "properties": {"case_id": {"type": "string"}}, "required": ["case_id"]}}}
COUNT = "Count from one to twenty in words."


def http_post(base, model, timeout=180):
    def post(body):
        full = {"model": model, "temperature": 0, "seed": 7, **body}
        req = urllib.request.Request(base.rstrip("/") + "/chat/completions", data=json.dumps(full).encode(),
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, {}
    return post


def _msg(body):
    return body["choices"][0]["message"]


def _user(text):
    return [{"role": "user", "content": text}]


def probe_tool_required(post):
    s, b = post({"messages": _user("Say hello to Geetha in one short sentence."), "tools": [LOOKUP_CASE_TOOL], "tool_choice": "required"})
    return "rejected" if s >= 400 else ("honoured" if _msg(b).get("tool_calls") else "ignored")


def probe_tool_none(post):
    s, b = post({"messages": _user("What is the status of case CASE-4417? Use the tool."), "tools": [LOOKUP_CASE_TOOL], "tool_choice": "none"})
    return "rejected" if s >= 400 else ("ignored" if _msg(b).get("tool_calls") else "honoured")


def probe_tool_named(post):
    s, b = post({"messages": _user("Say hello to Geetha in one short sentence."), "tools": [LOOKUP_CASE_TOOL],
                 "tool_choice": {"type": "function", "function": {"name": "lookup_case"}}})
    return "rejected" if s >= 400 else ("honoured" if _msg(b).get("tool_calls") else "ignored")


def probe_n(post):
    s, b = post({"messages": _user("Name a book genre."), "n": 2, "temperature": 0.8})
    return "rejected" if s >= 400 else ("honoured" if len(b["choices"]) == 2 else "ignored")


def probe_stop(post):
    s, b = post({"messages": _user("Say hello to Geetha in one short sentence."), "stop": ["Geetha"]})
    return "rejected" if s >= 400 else ("ignored" if "Geetha" in (_msg(b).get("content") or "") else "honoured")


def _limit(post, field):
    s, b = post({"messages": _user(COUNT), field: 5})
    if s >= 400:
        return "rejected"
    used = b.get("usage", {}).get("completion_tokens")
    if used is None:
        return "inconclusive"
    return "honoured" if used <= 5 else "ignored"


def probe_max_tokens(post):
    return _limit(post, "max_tokens")


def probe_max_completion_tokens(post):
    return _limit(post, "max_completion_tokens")


def probe_json_schema(post):
    schema = {"type": "json_schema", "json_schema": {"name": "case", "strict": True, "schema": {"type": "object", "properties": {
        "case_id": {"type": "string"}, "action": {"type": "string", "enum": ["refund", "replace", "escalate"]}},
        "required": ["case_id", "action"], "additionalProperties": False}}}
    s, b = post({"messages": _user("Case CASE-4417: Tanishka received a damaged book and wants a new copy. Reply with the case id and action."),
                 "response_format": schema})
    if s >= 400:
        return "rejected"
    try:
        obj = json.loads(_msg(b).get("content") or "")
        return "honoured" if set(obj) == {"case_id", "action"} and obj["action"] in ("refund", "replace", "escalate") else "ignored"
    except (ValueError, TypeError):
        return "ignored"


def probe_logprobs(post):
    s, b = post({"messages": _user("Say hello."), "logprobs": True, "top_logprobs": 2})
    return "rejected" if s >= 400 else ("honoured" if b["choices"][0].get("logprobs") else "ignored")


def probe_seed(post, runs=3):
    outs = []
    for _ in range(runs):
        s, b = post({"messages": _user("Write a six-word slogan for a book store."), "temperature": 0.9, "seed": 42})
        if s >= 400:
            return "rejected"
        outs.append(_msg(b).get("content"))
    distinct = len(set(outs))
    return "honoured" if distinct == 1 else ("ignored" if distinct == runs else "inconclusive")


def probe_unknown_field(post):
    s, _ = post({"messages": _user("Say hello."), "frobnicate": True})
    return "rejected" if s >= 400 else "accepted silently"


PROBES = {"tool_choice=required": probe_tool_required, "tool_choice=none": probe_tool_none, "tool_choice=named": probe_tool_named,
          "n=2": probe_n, "stop": probe_stop, "max_tokens": probe_max_tokens, "max_completion_tokens": probe_max_completion_tokens,
          "response_format=json_schema": probe_json_schema, "logprobs": probe_logprobs, "seed": probe_seed, "unknown field": probe_unknown_field}


def run_all(post, server_version, source):
    """source is 'live' for a real server; anything else marks a stand-in or recording."""
    return {"server_version": server_version, "source": source, "matrix": {name: fn(post) for name, fn in PROBES.items()}}
