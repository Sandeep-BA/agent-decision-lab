"""Timeouts on the wall clock versus a monotonic clock, with an injectable clock. Author: Sandeep Belgavi.

The two call helpers take the clock and the sleep function as parameters, so a
test can step a fake wall clock without touching the machine's clock.
"""
import time


def call_with_wall_deadline(call, budget_s, wall=time.time, sleep=time.sleep):
    deadline = wall() + budget_s          # wrong clock for a duration
    while not call.done():
        if wall() >= deadline:
            call.cancel()
            return "timed out"
        sleep(0.05)
    return "done"


def call_with_budget(call, budget_s, now=time.monotonic, sleep=time.sleep):
    deadline = now() + budget_s
    while not call.done():
        if now() >= deadline:
            call.cancel()
            return "timed out"
        sleep(0.05)
    return "done"


class FakeClocks:
    """True time advances only through sleep(); the wall clock can step once."""

    def __init__(self, start, step_at, step_by, wall0=1000.0, tick=0.25):
        self.true, self.step_at, self.step_by, self.wall0, self.tick = float(start), step_at, step_by, wall0, tick

    def monotonic(self):
        return self.true

    def wall(self):
        return self.wall0 + self.true + (self.step_by if self.true >= self.step_at else 0)

    def sleep(self, _seconds):
        self.true += self.tick


class FakeCall:
    def __init__(self, clocks, duration):
        self.clocks, self.start, self.duration, self.cancelled = clocks, clocks.true, duration, False

    def done(self):
        return self.clocks.true - self.start >= self.duration

    def cancel(self):
        self.cancelled = True


CALLS = [("CASE-8101", 0, 12), ("CASE-8102", 4, 41), ("CASE-8103", 9, 7), ("CASE-8104", 15, 26), ("CASE-8105", 22, 18), ("CASE-8106", 30, 33)]


def run(clock_source, step_at=20, step_by=60, budget=30):
    rows = []
    for case, start, duration in CALLS:
        clocks = FakeClocks(start, step_at, step_by)
        call = FakeCall(clocks, duration)
        if clock_source == "wall":
            result = call_with_wall_deadline(call, budget, wall=clocks.wall, sleep=clocks.sleep)
        else:
            result = call_with_budget(call, budget, now=clocks.monotonic, sleep=clocks.sleep)
        ended = clocks.true
        if result == "timed out" and duration <= budget:
            result = "false timeout"
        rows.append({"case": case, "result": result, "ended_at_s": ended,
                     "seconds_past_budget": max(0.0, ended - (start + budget)),
                     "downstream_after_cancel_s": max(0.0, start + min(duration, budget) - ended) if result != "done" else 0.0})
    return rows


def downstream_budget(budget, propagation, skew_s, transit_s=0.5):
    """Budget the downstream service computes on arrival.

    remaining: the caller sends the time left; downstream starts its own timer.
    absolute: the caller sends its wall deadline; downstream compares with its own
    wall clock, which is skew_s ahead of the caller's.
    """
    if propagation == "remaining":
        return budget - transit_s
    return budget - transit_s - skew_s
