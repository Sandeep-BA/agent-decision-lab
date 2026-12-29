"""Move usage that an older version stored in the wrong place back into its field. Author: Sandeep Belgavi."""

COUNTS = ("input_tokens", "output_tokens", "total_tokens")


def repair(saved):
    """saved is one dumped message (a dict). Returns (dict, action); the input is not changed."""
    extra = dict(saved.get("additional_kwargs") or {})
    if saved.get("type") not in ("ai", "assistant") or "usage_metadata" not in extra:
        return saved, "nothing to do"
    usage = extra["usage_metadata"]
    if saved.get("usage_metadata"):
        return saved, "skipped: the field already has a value"
    if not isinstance(usage, dict) or not all(isinstance(usage.get(k), int) for k in COUNTS):
        return saved, "skipped: incomplete usage"
    del extra["usage_metadata"]
    return {**saved, "usage_metadata": usage, "additional_kwargs": extra}, "moved"
