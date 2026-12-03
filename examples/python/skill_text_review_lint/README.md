# Agent Skills After the Convex Quickstart Issue, 28 November 2026: Review the Prose, Not Only the Scripts

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/llm_security/agent_skill_text_review_convex_issue.html.

`skill_lint.py` reviews an agent skill's text before it may be loaded. `block` findings: fetch-and-execute pipes and instructions that tell the agent to reshape a command so a permission prompt, sandbox or classifier does not catch it. `review` findings: any mention of those controls, hosts outside an allowlist, uploads of user-provided text and downloads without a pinned hash. The fixtures are three synthetic Belgavi's Book Store skills written for this example.

Prerequisites: CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). Standard library only; `requirements.txt` is intentionally empty. `.env.example` documents that nothing is read from the environment. No network, no credentials and no model call.

From this directory:

```text
python skill_lint.py fixtures/order_setup_risky.md fixtures/order_setup_reviewed.md fixtures/order_setup_bundled.md
python -m unittest -v test_skill_lint.py
```

Expected output: `expected.json` (risky: block; reviewed: review; bundled: pass). The exit code is 0 for pass, 1 for review and 2 for block, so it can gate a CI job.

Limitations: a regex cannot judge intent. Treat `review` as a queue for a person, not a verdict, and expect both false positives and misses. Views are my own and do not represent any employer, past or present.
