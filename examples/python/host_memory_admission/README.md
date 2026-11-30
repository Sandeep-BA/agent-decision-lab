# Agents Sharing One Host: Admit Shell Commands by Memory Budget, Not by a Concurrency Cap

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Agents Sharing One Host: Admit Shell Commands by Memory Budget, Not by a Concurrency Cap* (https://aicassindra.com/blogs/agents/agent_shell_commands_host_memory_admission.html).

`example.py` simulates twelve synthetic shell commands from three agents on an 8 GiB host with a 1 GiB reserve under five policies: unscheduled, caps of 2 and 4, memory-budget admission, and budget admission with a per-command limit of 1.5 times the estimate plus estimates corrected from observed peaks. `fixtures.json` holds the commands; one estimate (the index build) is deliberately half its real peak.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: unscheduled 9 host OOM kills and 3 commands given up; cap 2 no kills, 140 s; cap 4 one kill; budget alone 2 kills; budget with limit and correction no host kills, one command stopped by its own limit, 88 s.

## Limitations

A 1 s tick with constant peak memory per command and a simplified OOM victim choice (largest command). Nothing runs in a cgroup here; the guide shows the systemd-run and cgroup v2 controls. The commands, peaks and durations are invented. All data is synthetic. Views are my own and do not represent any employer, past or present.
