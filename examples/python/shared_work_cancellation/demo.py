"""Cancel a caller, reuse the work, bound a hang. Author: Sandeep Belgavi."""
import asyncio, json, tempfile
from pathlib import Path
from shared import fake_git, fetch_shared


async def main():
    out = {}
    with tempfile.TemporaryDirectory() as d:
        counter, inflight = {}, {}
        run = fake_git(0.2, d, counter)
        first = asyncio.ensure_future(fetch_shared("catalogue", run, inflight, timeout_s=1.0))
        await asyncio.sleep(0.05)
        first.cancel()
        try:
            await first
        except asyncio.CancelledError:
            out["first_caller"] = "cancelled"
        out["second_caller"] = await fetch_shared("catalogue", run, inflight, timeout_s=1.0)
        out["fetches_started"] = counter["catalogue"]
        hang = fake_git(5.0, d, counter)
        try:
            await fetch_shared("returns", hang, inflight, timeout_s=0.3)
        except asyncio.TimeoutError:
            out["hang"] = "timed out"
        out["locks_left"] = sorted(p.name for p in Path(d).iterdir())
    return out

RESULT = asyncio.run(main())

if __name__ == "__main__":
    print(json.dumps(RESULT, indent=2))
