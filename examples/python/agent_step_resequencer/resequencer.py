"""Resequencer for numbered step results. Author: Sandeep Belgavi."""
import heapq


class Resequencer:
    def __init__(self, capacity, gap_timeout, late_policy="reject"):
        if capacity < 1 or gap_timeout < 1 or late_policy not in ("reject", "deliver"):
            raise ValueError("invalid resequencer settings")
        self.capacity, self.gap_timeout, self.late_policy = capacity, gap_timeout, late_policy
        self.next, self.heap, self.delivered = 1, [], set()

    def offer(self, seq, payload, tick):
        """Accept one message at a tick and return the decisions it caused."""
        if seq < self.next:
            if seq in self.delivered:
                return [("duplicate", seq, payload)]
            if self.late_policy == "reject":
                return [("late", seq, payload)]
            self.delivered.add(seq)
            return [("out_of_order", seq, payload)]
        if any(s == seq for s, _, _ in self.heap):
            return [("duplicate", seq, payload)]
        heapq.heappush(self.heap, (seq, tick, payload))
        out = []
        self._release(out)
        return out + self.expire(tick)

    def expire(self, tick):
        """Apply the capacity and gap-timeout rules; call this from a timer too."""
        out = []
        while self.heap and (len(self.heap) > self.capacity or tick - min(t for _, t, _ in self.heap) >= self.gap_timeout):
            lowest = self.heap[0][0]
            out += [("lost", s, None) for s in range(self.next, lowest)]
            self.next = lowest
            self._release(out)
        return out

    def _release(self, out):
        while self.heap and self.heap[0][0] == self.next:
            seq, _, payload = heapq.heappop(self.heap)
            out.append(("deliver", seq, payload))
            self.delivered.add(seq)
            self.next += 1
        return out
