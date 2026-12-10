"""A waiter that occupies a worker of a bounded pool, reproduced with the standard library.

Author: Sandeep Belgavi. This is the mechanism behind the LangGraph 1.3.0 fix (PR 10018), written from
scratch: a stream loop submits a blocking "wait for output" job to the same pool that runs the tasks.
With one worker the waiter holds it and the producing task never starts. The fix returns a Future that
put() resolves, so waiting never takes a worker.
"""
from __future__ import annotations

import queue
import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor, wait, FIRST_COMPLETED


class OutputQueue:
    def __init__(self):
        self.items: queue.SimpleQueue = queue.SimpleQueue()
        self._sem = threading.Semaphore(0)
        self._waiters: list[Future] = []
        self._lock = threading.Lock()

    def put(self, item):
        self.items.put(item)
        self._sem.release()
        with self._lock:
            waiters, self._waiters = self._waiters, []
        for f in waiters:
            if not f.done():
                f.set_result(True)

    def blocking_wait(self, timeout=None):
        """Old style: a job that blocks a thread until an item arrives."""
        got = self._sem.acquire(timeout=timeout)
        if got:
            self._sem.release()
        return got

    def waiter(self) -> Future:
        """New style: a Future resolved by put(); no thread is consumed while waiting."""
        f: Future = Future()
        with self._lock:
            if not self.items.empty():
                f.set_result(True)
            else:
                self._waiters.append(f)
        return f


def task(q: OutputQueue, name: str, seconds: float):
    time.sleep(seconds)
    q.put({"task": name, "progress": "done"})
    return name


def run_step(max_workers: int, n_tasks: int, waiter_style: str, timeout: float = 2.0, task_seconds: float = 0.2):
    """One step: submit the waiter first (as the old loop did), then the tasks; stream outputs as they arrive."""
    q = OutputQueue()
    pool = ThreadPoolExecutor(max_workers=max_workers)
    started = time.perf_counter()
    if waiter_style == "pool_job":
        w = pool.submit(q.blocking_wait, timeout)
    else:
        w = q.waiter()
    futures = [pool.submit(task, q, f"task-{i}", task_seconds) for i in range(n_tasks)]
    first, _ = wait([w], timeout=timeout, return_when=FIRST_COMPLETED)
    first_output_after = round(time.perf_counter() - started, 2) if first and w.result() else None
    wait(futures, timeout=timeout + n_tasks * task_seconds)
    done = sum(f.done() for f in futures)
    pool.shutdown(wait=False, cancel_futures=True)
    return {"workers": max_workers, "tasks": n_tasks, "waiter": waiter_style,
            "first_output_after_s": first_output_after, "tasks_done": done,
            "total_s": round(time.perf_counter() - started, 2)}


if __name__ == "__main__":
    import json
    rows = [run_step(1, 1, "pool_job"), run_step(1, 1, "future"),
            run_step(2, 2, "pool_job"), run_step(2, 2, "future")]
    print(json.dumps(rows, indent=2))
