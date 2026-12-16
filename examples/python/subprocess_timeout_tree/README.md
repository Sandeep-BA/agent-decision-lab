# subprocess_timeout_tree

**Author: Sandeep Belgavi**

Companion to the guide *Python subprocess.run Timeouts Wait for Grandchildren on Windows: Kill the Tree* on aicassindra.com
(https://aicassindra.com/blogs/guides/python_subprocess_timeout_grandchild_pipe.html).

On Windows, `subprocess.run(..., capture_output=True, timeout=...)` kills the child on time and then calls
`communicate()` again to collect output. If the child started a grandchild that inherited the output pipe, that call
waits until the grandchild exits. A 1 s timeout took 8.2 s with an 8 s grandchild and 20.2 s with a 20 s one.

- `probe_run_timeout.py` reproduces the measurement table (Windows only: it uses `tasklist` and `taskkill`).
- `bounded.py` contains `run_bounded`, which kills the whole tree on timeout (`taskkill /T /F` on Windows, a new
  session plus `os.killpg` on POSIX) and bounds the second `communicate()` too.
- `recorded_run.json` is the probe output on Windows 11 with CPython 3.13.5, plus the type of
  `TimeoutExpired.stdout` with and without `text=True`.

Files: probe_run_timeout.py, bounded.py, test_bounded.py, recorded_run.json, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer (`process_group` needs 3.11 if you adapt the POSIX branch); recorded with Python 3.13.5 on
Windows 11. Standard library only. The Windows test uses PowerShell's `Get-CimInstance` to look for survivors;
the POSIX test uses `pgrep`.

## Run

```
python probe_run_timeout.py
python bounded.py
python -m unittest -v
```

## Expected results

From `recorded_run.json`, every call with `timeout=1`:

| Case | Elapsed | Left running |
| --- | --- | --- |
| child only, capture_output | 1.07 s | none |
| grandchild inherits the pipe, 8 s grandchild | 8.20 s | none, it had finished |
| grandchild inherits the pipe, 20 s grandchild | 20.19 s | none, it had finished |
| grandchild inherits the pipe, output to DEVNULL | 1.08 s | the grandchild |
| grandchild output to DEVNULL, capture_output | 1.11 s | the grandchild |
| Popen, taskkill /T /F, communicate | 1.68 s and 1.73 s | none |

`python bounded.py` prints a `TimeoutError` after about 1.6 s with the partial output `'child started\n'`.
Timings vary by machine; the shape does not.

## Tests

Three tests, all passing on Windows 11 with Python 3.13.5 (about 8 s): the bounded helper raises within 3 s, includes
the partial output and leaves no tagged process running; a normal command returns its output; and on Windows plain
`run` with a 4 s grandchild takes at least 3.5 s and gives `TimeoutExpired.stdout` as `str` with `text=True`.

## Limitations

- Measured on Windows only. On Linux and macOS, `run` takes the `wait()` branch; from the source it should return near
  the deadline and leave the grandchild running. The POSIX branch of `run_bounded` was not run for this example.
- `taskkill /T` follows parent process ids. A process that was started with a job breakaway, or whose parent already
  exited, is not found; a job object is the robust alternative.
- A grandchild that starts its own session on POSIX escapes `killpg`.
