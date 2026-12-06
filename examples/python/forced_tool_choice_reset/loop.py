"""Framework-free loop with a forced first tool call. Author: Sandeep Belgavi."""


def choose_tool_setting(step, calls_so_far, reset=True):
    if not reset:
        return "lookup_return"
    if step == 0 and "lookup_return" not in calls_so_far:
        return "lookup_return"
    return "auto"


def scripted_model(setting):
    """Obeys the constraint: a forced setting always produces a tool call."""
    if setting in ("required", "lookup_return"):
        return {"tool": "lookup_return", "args": {"case_id": "CASE-5120"}}
    return {"text": "Return for CASE-5120 is approved."}


def run(reset=True, max_calls=6):
    calls, sent = [], []
    for step in range(max_calls):
        setting = choose_tool_setting(step, calls, reset)
        sent.append(setting)
        out = scripted_model(setting)
        if "text" in out:
            return {"result": out["text"], "model_calls": len(sent), "settings_sent": sent}
        calls.append(out["tool"])
    return {"result": "turn limit reached", "model_calls": len(sent), "settings_sent": sent}
