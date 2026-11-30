# Anthropic Python SDK 2.14 Lets proxy= Win Over HTTPS_PROXY: What Changes for NO_PROXY Hosts

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/llm/anthropic_python_sdk_2_14_proxy_precedence.html.

`example.py` models how `DefaultHttpxClient` in anthropic-sdk-python 2.13.0 and 2.14.0 builds its proxy mounts and how httpx2 picks the most specific one, for host names. `probe.py` sends real requests through local listeners (a fake upstream, proxy A from the environment, proxy B from `proxy=`) and records which one received each request. `probe_mounts.py` asks the installed SDK which mount pattern serves each fixture URL without sending anything. `measured.jsonl`, `mounts-2.13.0.json` and `mounts-2.14.0.json` are recorded runs.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). The model and tests use only the standard library. The probes need a virtual environment per version with `anthropic==2.13.0` or `anthropic==2.14.0` (both pull `httpx2==2.16.2`).

## Commands

From this directory:

```text
python -m unittest -v test_example.py
python example.py
<venv-2.13.0>/python probe_mounts.py > mounts-2.13.0.json
<venv-2.14.0>/python probe.py
```

## Expected output

Seven of the thirteen scenarios change route on upgrade, for example `proxy=` B with `HTTPS_PROXY` A goes to A on 2.13.0 and to B on 2.14.0, and `trust_env=False` with `HTTP_PROXY` set uses the proxy on 2.13.0 and goes direct on 2.14.0. The tests check the model against all three recorded files.

## Limitations

No IP or CIDR entries in `NO_PROXY`, no ports in patterns, and no system proxy settings, which urllib reads on Windows and macOS when no variable is set. The API key in the probe is a placeholder and no request leaves the machine. All data is synthetic. Views are my own and do not represent any employer, past or present.
