# Together AI Lao Distillation, 26 November 2026: A Narrow Fine-Tune Erased Thai, So Score Retention at Every Checkpoint

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/llm/narrow_finetune_retention_sets_lao_thai.html.

`model.py` is the reference model behind the lab "Narrow fine-tune checkpoints" (same rules as the browser model, checked by a parity test in the site repository). It draws synthetic evaluation curves for a target score that rises and saturates and a retention score that loses points after an onset, reduced by the share of retention data in the mix, and picks a checkpoint by best target score, best target within a retention tolerance, or early stop at the first breach. `run.py` prints every preset.

Prerequisites: CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). Standard library only; `requirements.txt` is intentionally empty. `.env.example` documents that nothing is read from the environment. No network, no credentials and no model call.

From this directory:

```text
python run.py
python run.py small_mix
python -m unittest -v test_model.py
```

Expected output: `expected.json`. Target-only selection picks step 525 with retention 4.4 (a 42.6-point loss); the guarded and early-stop rules keep step 0; with 10 percent retention data the guarded rule picks step 50 with retention 45.1.

Limitations: synthetic curves, not training. They are only shaped after the pattern Together AI reported and do not reproduce its numbers. Views are my own and do not represent any employer, past or present.
