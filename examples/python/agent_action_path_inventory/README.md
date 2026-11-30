# An Agent Control Only Checks What Crosses It: Map 15 Action Paths Before Trusting a Gateway

Author: **Sandeep Belgavi**.

Original teaching example, companion to *An Agent Control Only Checks What Crosses It: Map 15 Action Paths Before Trusting a Gateway* (https://aicassindra.com/blogs/llm_security/agent_control_placement_action_paths.html).

`inventory.py` lists the 15 action paths of arXiv 2611.15223 (guardscope), records the channels a synthetic refund agent actually uses with the controls each crosses, and counts a control as covering a channel only when its must-deny probe was refused and a deny record appeared.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: 3 of 8 channels are checked (HTTP and stdio tool-server calls and the shell tool at dispatch) and 5 are bypassed; with an egress filter the courier call moves to prevented, and the filter is listed as unverified because its probe left no deny record.

## Limitations

Probe results are recorded inputs; nothing inspects a real system. Path names follow the paper and its Apache-2.0 repository. All data is synthetic. Views are my own and do not represent any employer, past or present.
