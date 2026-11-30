"""Input tokens paid across an agent run: raw history, observation masking and LLM summarization. Author: Sandeep Belgavi.

A cost model, not a model run. Token sizes are synthetic and deterministic; the strategies follow the shapes
described in arXiv 2508.21433 (rolling window M for masking; summarize N turns at once and keep the last M).
Standard library only.
"""
import json

SYSTEM, TASK, REASON, ACTION, PLACEHOLDER = 1500, 400, 150, 60, 12
SUMMARY_OUT = 700


def observations(turns, seed=7):
    """Deterministic observation sizes: mostly 300 to 2,500 tokens, every seventh turn a 6,000-token file or log."""
    x, out = seed, []
    for t in range(turns):
        x = (x * 1103515245 + 12345) % (2 ** 31)
        out.append(6000 if t % 7 == 6 else 300 + x % 2200)
    return out


def context_for_call(obs, t, strategy, m, n):
    """Tokens sent on the model call that starts turn t (0-based), before that turn's output."""
    base = SYSTEM + TASK
    if strategy == 'raw':
        return base + sum(REASON + ACTION + o for o in obs[:t])
    if strategy == 'mask':
        return base + sum(REASON + ACTION + (o if i >= t - m else PLACEHOLDER) for i, o in enumerate(obs[:t]))
    if strategy == 'summary':
        done = (max(0, t - m) // n) * n  # turns already folded into summaries
        return base + (SUMMARY_OUT if done else 0) + sum(REASON + ACTION + o for o in obs[done:t])
    raise ValueError(strategy)


def run(turns, strategy, m=10, n=21):
    obs = observations(turns)
    calls, summary_calls, summary_input = [], 0, 0
    folded = 0
    for t in range(turns):
        if strategy == 'summary':
            target = (max(0, t - m) // n) * n
            while folded < target:  # one summarizer call per N turns; it reads the old summary and the N turns
                chunk = obs[folded:folded + n]
                summary_input += SYSTEM + (SUMMARY_OUT if folded else 0) + sum(REASON + ACTION + o for o in chunk)
                summary_calls += 1
                folded += n
        calls.append(context_for_call(obs, t, strategy, m, n))
    agent_in = sum(calls)
    return {'turns': turns, 'strategy': strategy, 'agent_input_tokens': agent_in, 'summarizer_calls': summary_calls,
            'summarizer_input_tokens': summary_input, 'summarizer_output_tokens': summary_calls * SUMMARY_OUT,
            'total_input_tokens': agent_in + summary_input, 'largest_context': max(calls),
            'observation_share_raw_last_call': round(sum(obs[:turns - 1]) / max(1, context_for_call(obs, turns - 1, 'raw', m, n)), 3)}


def scenario():
    out = {s: run(44, s) for s in ('raw', 'mask', 'summary')}
    out['summary_elongated_52_turns'] = run(52, 'summary')
    out['mask_window_sweep'] = {m: run(44, 'mask', m=m)['total_input_tokens'] for m in (1, 5, 10, 20)}
    r = out['raw']['total_input_tokens']
    out['relative_to_raw'] = {k: round(out[k]['total_input_tokens'] / r, 3) for k in ('mask', 'summary', 'summary_elongated_52_turns')}
    return out


if __name__ == '__main__':
    print(json.dumps(scenario(), indent=2))
