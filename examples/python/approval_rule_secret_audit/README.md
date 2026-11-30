# A Remembered Agent Approval Can Store the Password: Audit Claude Code Allow Rules Before They Reach Git

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Remembered Agent Approval Can Store the Password: Audit Claude Code Allow Rules Before They Reach Git* (https://aicassindra.com/blogs/llm_security/agent_approval_rules_store_secrets.html).

`audit.py` reads `permissions.allow`, `ask` and `deny` rules from Claude Code settings files and looks inside each `Bash(...)` or `PowerShell(...)` rule for credentials given by context: secret-named environment assignments, `sshpass -p`, `mysql -p`, `--password=`, `curl -u`, URL user info and Authorization headers. References such as `$PGPASSWORD` are not flagged. Values are never printed, only a short SHA-256 fingerprint. `scan_git_history` reads every committed version of `.claude/settings*.json`. The fixture holds six synthetic credentials.

## Prerequisites

CPython 3.11 or newer and git on PATH. Standard library only.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: six findings in the fixture, none of which a format-only token scanner flags; the reference form is not flagged; in a throwaway repository where the file was committed and then deleted and ignored, all six are still in history and none in the current tree.

## Limitations

Pattern detection has false negatives (a password passed in an unusual flag) and false positives; treat a finding as a prompt to rotate, and a clean result as one signal among several. All data is synthetic. Views are my own and do not represent any employer, past or present.
