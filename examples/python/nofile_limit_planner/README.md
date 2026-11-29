# Too Many Open Files: Soft and Hard RLIMIT_NOFILE, systemd LimitNOFILE and Runtimes That Raise It

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/networking/linux_open_file_limit_nofile.html.

`example.py` works out the soft open-file limit a service runs with from its systemd `LimitNOFILE=` line (or the systemd default of soft 1024 and hard 524288), whether the runtime raises the soft limit to the hard one at startup (HotSpot with MaxFDLimit, Go 1.19+, Node.js; not CPython), and compares it with a descriptor budget. `parse_proc_limits` reads the `Max open files` row of `/proc/<pid>/limits`.

## Prerequisites

CPython 3.11 or newer. It reads no system state; run it anywhere.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json` holds the six cases in `cases.json`.

## Limitations

A planner over documented defaults. Distributions can change `DefaultLimitNOFILE=` in system.conf, and containers inherit limits from the runtime, so confirm with `/proc/<pid>/limits` on the host. `infinity` is mapped to 1048576 as a placeholder for the kernel's fs.nr_open cap; read the real value on your host. All data is synthetic. Views are my own and do not represent any employer, past or present.
