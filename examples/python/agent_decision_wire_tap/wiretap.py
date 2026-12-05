"""Best-effort wire tap. Author: Sandeep Belgavi."""
import copy
import queue
import threading


class WireTap:
    def __init__(self, observers, capacity=1000):
        self.q = queue.Queue(maxsize=capacity)
        self.observers = observers
        self.dropped = 0
        self.observer_failures = 0
        threading.Thread(target=self._run, daemon=True).start()

    def publish(self, record):
        try:
            self.q.put_nowait(copy.deepcopy(record))
        except queue.Full:
            self.dropped += 1

    def _run(self):
        while True:
            record = self.q.get()
            for observe in self.observers:
                try:
                    observe(record)
                except Exception:
                    self.observer_failures += 1
            self.q.task_done()


def simulate(policy, decisions=200, gap_ms=0.01, capacity=20, service_ms=50.0):
    """Virtual-clock model of one grader behind a bounded queue."""
    queue_free_at = []  # completion times of records queued or in service
    now = 0.0
    accepted = dropped = 0
    waited = 0.0
    busy_until = 0.0
    for i in range(decisions):
        now = max(now, i * gap_ms)
        queue_free_at = [t for t in queue_free_at if t > now]
        if len(queue_free_at) >= capacity + 1:
            if policy == "drop":
                dropped += 1
                continue
            earliest = min(queue_free_at)
            waited += earliest - now
            now = earliest
            queue_free_at = [t for t in queue_free_at if t > now]
        start = max(now, busy_until)
        busy_until = start + service_ms
        queue_free_at.append(busy_until)
        accepted += 1
    return {"policy": policy, "accepted": accepted, "dropped": dropped, "burst_ms": round(now, 2), "main_path_wait_ms": round(waited, 2)}
