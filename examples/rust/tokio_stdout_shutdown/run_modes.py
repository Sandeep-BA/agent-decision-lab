"""Run each mode against a reader that starts late, and against a closed pipe. Author: Sandeep Belgavi."""
import json
import os
import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LINE = b"CASE-2801 refund approved\n"
LINES = 40_000  # about 1 MB: more than a pipe holds, less than one internal write of tokio (2 MB)
READER_DELAY = 1.5
MODES = ("shutdown_exit", "flush_exit", "drop_exit", "shutdown_return", "drop_return")


def slow_reader(exe, mode):
    """Read stdout only after a delay, as a busy log collector or a pager would do."""
    p = subprocess.Popen([exe, mode, str(LINES)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    time.sleep(READER_DELAY)
    out, err = p.communicate(timeout=30)
    words = err.decode().split()
    waited = int(words[2]) if words[:2] == ["ok", "after"] else None
    return len(out), words[0], waited


def closed_pipe(exe, mode):
    """Give the program a stdout pipe that nobody reads any more."""
    r, w = os.pipe()
    os.close(r)
    try:
        err = subprocess.run([exe, mode], stdout=w, stderr=subprocess.PIPE, timeout=30).stderr.decode()
    finally:
        os.close(w)
    return "ok" if err.startswith("ok") else err.strip()


def measure(exe, runs):
    total = LINES * len(LINE)
    out = {"runs": runs, "bytes_written": total, "slow_reader": {}, "closed_pipe": {}}
    with ThreadPoolExecutor(5) as pool:
        for mode in MODES:
            res = list(pool.map(lambda _: slow_reader(exe, mode), range(runs)))
            out["slow_reader"][mode] = {
                "complete": sum(n == total for n, _, _ in res),
                "bytes_received": [min(n for n, _, _ in res), max(n for n, _, _ in res)],
                "reported": dict(Counter(w for _, w, _ in res)),
                "waited_ms": [min(w for _, _, w in res), max(w for _, _, w in res)],
            }
        for mode in ("shutdown_return", "flush_exit"):
            out["closed_pipe"][mode] = dict(Counter(pool.map(lambda _: closed_pipe(exe, mode), range(runs))))
    return out


def main():
    exe = str(Path(sys.argv[1]).resolve())
    out = measure(exe, int(sys.argv[2]) if len(sys.argv) > 2 else 10)
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
