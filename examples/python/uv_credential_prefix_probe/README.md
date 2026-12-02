# uv 0.13.11 Sends the Credential for the Most Specific Index Path

Author: **Sandeep Belgavi**.

Original teaching example, companion to *uv 0.13.11 Sends the Credential for the Most Specific Index Path* (https://aicassindra.com/blogs/security/uv_0_13_11_credential_longest_prefix.html).

`example.py` starts a local PEP 503 index on 127.0.0.1 with HTTP Basic authentication: paths under `/team/private/` need the user `private`, everything else under `/team/` needs the user `team`. Passwords are random for each run. The package `shelfnote` exists only on the private index. The script downloads uv 0.13.10 and 0.13.11 from their GitHub releases, checks each archive against the pinned SHA-256 from the release's `.sha256` file, and runs the same `uv pip compile` with the private index as `--index-url` and the parent as `--extra-index-url`, once with the wheel inside the index and once under a separate `/team/private/files/` path. The server records the user sent on every request. `expected_credential` is the longest-prefix rule from the article and decides what the server accepts.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5 on Windows x64), standard library only. Network access to github.com for the two pinned downloads (cached in `.uv/`, ignored by Git). Windows, Linux and macOS on x86_64 or arm64 (Windows arm64 is not pinned). Configuration files, `UV_*` variables, the keyring and netrc are disabled for the child process.

## Commands

From this directory:

```text
python example.py                       # run both versions and both layouts, compare with expected.json
python -m unittest -v test_example.py   # offline: selection rule and the recorded runs
RUN_UV=1 python -m unittest -v test_example.py   # also re-run the live probe
```

## Expected output

In both layouts both versions fetch `/team/shelfnote/` as `team` and the private project page as `private`. uv 0.13.10 then sends `team` for the wheel, receives 401 and exits with status 2. uv 0.13.11 sends `private`, resolves `shelfnote==0.1.0` and exits with 0. The recording was stable across four consecutive runs on the recording host.

## Limitations

One host and one index layout; redirects, keyring providers and netrc are not exercised. Embedding credentials in index URLs is done only because the server is local and the passwords are random; use environment variables or a keyring for real indexes. The selection rule describes this example's server, not every repository manager. Views are my own and do not represent any employer, past or present.

## Configuration

`.env.example` documents the optional `RUN_UV` switch. No real credentials are used or needed.
