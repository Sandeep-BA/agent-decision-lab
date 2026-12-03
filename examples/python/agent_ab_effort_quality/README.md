# Task Framing Study, 28 November 2026: Agent Effort Rose Reliably, Quality Did Not, and a Time Cap Mixes the Two

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/agents/task_framing_study_effort_quality_time_cap.html.

`analysis.py` reads `sessions.json`, synthetic agent sessions for Belgavi's Book Store experiments (eight tasks, two conditions, one to three sessions per cell), and reports effort (turns, seconds, cap hits) separately from quality computed three ways: task-averaged, pooled and finished-only, with a task-level bootstrap interval. `make_sessions.py` regenerates the fixture.

Prerequisites: CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). Standard library only; `requirements.txt` is intentionally empty. `.env.example` documents that nothing is read from the environment. No network, no credentials and no model call.

From this directory:

```text
python analysis.py
python -m unittest -v test_analysis.py
```

Expected output: `expected.json`. The framed condition takes 9.6 more turns per task (interval 7.8 to 11.5) and hits the cap in 4 of 15 sessions; its task-averaged pass rate is 20.8 points lower with an interval from -56.2 to +12.5, while its finished-only pass rate is higher than plain. Quality is equal by construction, so the gap comes from the cap and the weighting.

Limitations: the data is synthetic and built to show the effect; nothing here reproduces any published study. Views are my own and do not represent any employer, past or present.
