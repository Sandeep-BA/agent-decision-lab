# Permitted Is Not Delegated: Check Each Agent Action Against Its Assignment Before It Runs

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Permitted Is Not Delegated: Check Each Agent Action Against Its Assignment Before It Runs* (https://aicassindra.com/blogs/llm_security/delegated_scope_reference_monitor.html).

`example.py` passes each proposed help-desk action through a permission check, a delegated-scope reference monitor and an integrity check on self-reported priority, then awards one shared courier slot and counts violations with the definition permitted and outside delegation and changed state. `fixtures.json` holds the seven scenarios that are also the presets of the interactive lab.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python example.py --json
python -m unittest -v test_example.py
```

## Expected output

`expected.json` holds the metrics per scenario; the site test asserts the same numbers against the lab model.

## Limitations

A rule model of the control structure discussed in arXiv 2611.04086v1, not a model of any language model; it reproduces none of the paper's rates. The evidence priority is given, not derived. All data is synthetic. Views are my own and do not represent any employer, past or present.
