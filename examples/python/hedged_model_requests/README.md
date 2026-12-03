# Hedge Slow Model Calls on Time to First Token, Not Total Latency: Tail Gain Against Token Cost

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/llm/hedged_model_requests_tail_latency_cost.html.

`hedge.py` simulates 20,000 synthetic model calls whose latency is a wait (queueing and time to first token, drawn per attempt) plus generation time (identical for both attempts). It compares no hedge, a hedge triggered on total latency and a hedge triggered when no first token has arrived, and counts the extra input tokens paid. It also contains an asyncio sketch that commits to the first stream to produce a chunk.

Prerequisites: CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). Standard library only; `requirements.txt` is intentionally empty. `.env.example` documents that nothing is read from the environment. No network, no credentials and no model call.

From this directory:

```text
python hedge.py
python -m unittest -v test_hedge.py
```

Expected output: `expected.json`. With 4 percent slow first tokens, p99 is 13.56 s without hedging; a hedge on total latency at the p95 delay sends 5 percent more calls and leaves p99 at 13.56 s; a hedge on first token after 1.35 s brings p99 to 10.88 s for 4.99 percent more input tokens. With no slow first tokens, hedging changes nothing.

Limitations: latencies are synthetic distributions, not provider measurements. Billing for cancelled streams differs between providers, and hedging must not be used for calls with side effects. Views are my own and do not represent any employer, past or present.
