# Re-Run an Agent Over Past Cases After a Prompt Fix: Pinned Inputs, a Diff Report and No Repeated Side Effects

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/system_design/agent_reprocess_past_cases_after_prompt_fix.html.

`model.py` is the reference model behind the lab "Reprocessing past agent cases" (same rules as the browser model, checked by a parity test in the site repository). It generates synthetic help-desk cases for Belgavi's Book Store, lets a deterministic stand-in play version 1 and version 2 of an agent, and applies one of three policies to the decisions that changed: report only, execute changes through keyed effects with compensation, or replay every decision as new. `run.py` prints the metrics of every preset.

Prerequisites: CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). Standard library only; `requirements.txt` is intentionally empty. `.env.example` documents that nothing is read from the environment. No network, no credentials and no model call.

From this directory:

```text
python run.py
python run.py keyed_effects
python -m unittest -v test_model.py
```

Expected output: `expected.json`. With 200 cases and pinned inputs, 25 decisions change (17 fixes, 8 regressions) and accuracy moves from 87.5 to 92 percent. Unpinned inputs add 16 changes caused by input drift. Naive replay executes 200 effects, 175 of them repeats; keyed effects execute 25 and repeat none, but on unpinned inputs they apply 24 wrong effects.

Limitations: both agent versions are rate-driven stand-ins, not models, and ground truth is known for every synthetic case. Rate limits, partial failures and effects that cannot be compensated are not modelled. Views are my own and do not represent any employer, past or present.
