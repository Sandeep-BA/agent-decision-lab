# When You Compact or Hand Off an Agent History, Keep the Error and Add a Truthful Note

Author: **Sandeep Belgavi**.

Original teaching example, companion to *When You Compact or Hand Off an Agent History, Keep the Error and Add a Truthful Note* (https://aicassindra.com/blogs/agents/agent_history_edits_truthful_note.html).

`history.py` builds four records from a synthetic catalog-agent history (one wrong price committed, one write whose receipt said ok but never landed): the unedited history, one with failed or wrong steps dropped, one with the wrong step rewritten as the agent's own correct action, and one that keeps every write, reconciles each receipt with the store and adds notes and open items. A checker compares every claim with the store.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: the unedited and the dropped records each make one claim the store contradicts (the lost write); the rewritten record makes two; the reconciled record makes none and states both open items, which match the work the store still needs.

## Limitations

Checks records only, against a dictionary standing in for the store. It does not measure model behaviour; the effect sizes in arXiv 2611.14654 come from the authors' own runs. All data is synthetic. Views are my own and do not represent any employer, past or present.
