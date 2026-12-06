# Argo CD 3.6.4 Lets Git Fetches Outlive the Request That Started Them

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/distributed/argo_cd_3_6_4_git_fetch_request_cancellation.html

An asyncio version of the pattern Argo CD 3.6.4 applies with `context.WithoutCancel`: shared work that one caller starts keeps running when that caller is cancelled, later callers join it, an independent timeout still bounds it, and a timeout cleans up its lock file.

## Prerequisites

Python 3.11 or later. Standard library only. Argo CD and git are not run; a fake fetch stands in for git.

## Commands

```text
python demo.py
python -m unittest discover -v
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

The demo cancels the first caller 0.05 s into a 0.2 s fetch: the fetch completes, a second caller reuses its result without starting another, and a hanging fetch is stopped by the 0.3 s timeout with no lock file left behind. Recorded on December 6, 2026.

## Limitations

Single process and a fake command. In Go, use `context.WithoutCancel` plus `context.WithTimeout`; in Python, `asyncio.shield` plus `asyncio.wait_for` as here.

Views are my own and do not represent any employer, past or present.
