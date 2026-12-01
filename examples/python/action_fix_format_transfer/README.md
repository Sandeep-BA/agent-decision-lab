# An Agent Fix for Invalid Actions Weakens When the Interface Format Changes: Measure Repair and Damage Separately

Author: **Sandeep Belgavi**.

Original teaching example, companion to *An Agent Fix for Invalid Actions Weakens When the Interface Format Changes: Measure Repair and Damage Separately* (https://aicassindra.com/blogs/agents/agent_invalid_action_fix_format_transfer.html).

`actions.py` renders an offered action list as JSON or as a numbered Markdown list (the two interface formats in arXiv 2611.18514), parses replies in either format, and rejects any action whose type and selector are not offered, before anything reaches a browser. `report()` computes an intervention's repair rate over actions that were invalid before it and its damage rate over actions that were valid, per format.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`. The gate makes the same four decisions in both formats (two accepted, one action not offered, one TYPE without a value or an unparseable reply). On the synthetic evaluation (200 actions per format, 60 invalid before), repair is 0.85 for JSON and 0.55 for Markdown, damage 0.05 for both; the pooled invalid share falls from 0.3 to 0.125, which hides the format difference.

## Limitations

The evaluation counts are synthetic, not the paper's data. No model, steering vector or browser is involved. All data is synthetic. Views are my own and do not represent any employer, past or present.
