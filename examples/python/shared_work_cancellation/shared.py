"""Shared work with its own lifetime. Author: Sandeep Belgavi."""
import asyncio
from pathlib import Path


async def fetch_shared(repo, run_git, inflight, timeout_s=90.0):
    task = inflight.get(repo)
    if task is None:
        task = asyncio.ensure_future(asyncio.wait_for(run_git(repo), timeout_s))
        inflight[repo] = task
        task.add_done_callback(lambda _t: inflight.pop(repo, None))
    return await asyncio.shield(task)


def fake_git(duration_s, lock_dir, counter):
    async def run(repo):
        counter[repo] = counter.get(repo, 0) + 1
        lock = Path(lock_dir) / (repo + ".lock")
        lock.write_text("held")
        try:
            await asyncio.sleep(duration_s)
            return f"fetched {repo}"
        finally:
            lock.unlink(missing_ok=True)
    return run
