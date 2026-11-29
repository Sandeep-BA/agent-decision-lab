"""Author: Sandeep Belgavi. Work out the open-file limit a Linux service really runs with, and its headroom.

Original example. It does not change any limit. It reads the inputs an operator has: the
`LimitNOFILE=` line of a systemd unit (or the manager default), the runtime, and a descriptor budget,
and applies documented rules:

  * systemd: `LimitNOFILE=N` sets soft and hard to N; `LimitNOFILE=S:H` sets them separately. Since
    systemd 240 the default passed to services is soft 1024, hard 524288 (NEWS, "CHANGES WITH 240").
  * HotSpot on Linux raises the soft limit to the hard limit at startup while -XX:+MaxFDLimit is on,
    which is the default (os_linux.cpp, globals.hpp in JDK 23).
  * Go programs that import os raise soft to hard since Go 1.19 (release notes).
  * Node.js raises the soft limit to the hard limit at startup (src/node.cc, PlatformInit).
  * CPython keeps the inherited soft limit unless the program calls resource.setrlimit.

On Linux, `/proc/<pid>/limits` shows the limits a running process actually has; `parse_proc_limits`
reads that format so the plan can be checked against a live process.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SYSTEMD_DEFAULT = (1024, 524288)
RAISES_SOFT_TO_HARD = {'java': 'HotSpot MaxFDLimit (default on)', 'go': 'Go 1.19+ when package os is imported',
                       'node': 'Node.js PlatformInit', 'python': None, 'c': None}


def parse_limit_nofile(line: str | None) -> tuple[int, int]:
    if not line:
        return SYSTEMD_DEFAULT
    m = re.fullmatch(r'\s*LimitNOFILE=(\d+|infinity)(?::(\d+|infinity))?\s*', line)
    if not m:
        raise ValueError(f'not a LimitNOFILE= line: {line!r}')
    conv = lambda v: 1 << 20 if v == 'infinity' else int(v)  # fs.nr_open default caps "infinity" at 1048576
    soft = conv(m[1])
    hard = conv(m[2]) if m[2] else soft
    if soft > hard:
        raise ValueError('soft limit above hard limit')
    return soft, hard


def parse_proc_limits(text: str) -> tuple[int, int]:
    m = re.search(r'^Max open files\s+(\d+|unlimited)\s+(\d+|unlimited)\s+files', text, re.M)
    if not m:
        raise ValueError('no "Max open files" line')
    return tuple(int(x) if x.isdigit() else -1 for x in m.groups())


def plan(unit_line: str | None, runtime: str, budget: dict[str, int], max_fd_limit: bool = True) -> dict:
    if runtime not in RAISES_SOFT_TO_HARD:
        raise ValueError('runtime must be one of ' + ', '.join(RAISES_SOFT_TO_HARD))
    soft, hard = parse_limit_nofile(unit_line)
    raiser = RAISES_SOFT_TO_HARD[runtime]
    if runtime == 'java' and not max_fd_limit:
        raiser = None
    effective = hard if raiser else soft
    need = sum(budget.values())
    headroom = effective - need
    return {'inherited': {'soft': soft, 'hard': hard}, 'raised_by': raiser, 'effective_soft': effective,
            'descriptors_needed': need, 'headroom': headroom,
            'verdict': 'ok' if headroom >= need * 0.25 else 'too tight' if headroom >= 0 else 'will hit EMFILE'}


def main(argv: list[str]) -> int:
    cases = json.loads(Path(__file__).with_name('cases.json').read_text(encoding='utf-8'))
    report = {}
    for name, c in cases.items():
        report[name] = plan(c.get('unit'), c['runtime'], c['budget'], c.get('max_fd_limit', True))
        print(name, json.dumps(report[name]))
    if '--write-expected' in argv:
        Path(__file__).with_name('expected.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
