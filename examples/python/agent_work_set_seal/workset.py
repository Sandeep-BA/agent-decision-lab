"""A sealable work set for an agent run: the runtime counterpart of model.py. Author: Sandeep Belgavi.

admit() before the work is handed out, done() when it finishes, seal() when the planner has nothing more to add.
wait() returns only when the set is sealed and every admitted item is done. A running item may admit children,
but must do so before calling its own done(), so the count cannot touch zero in between.
"""
import threading


class SealedError(RuntimeError):
    pass


class WorkSet:
    def __init__(self):
        self._cv = threading.Condition()
        self._outstanding = 0
        self._admitted = 0
        self._sealed = False

    def admit(self, by_running_item=False):
        with self._cv:
            if self._sealed and not by_running_item:
                raise SealedError('the planner sealed this work set; start a new run for more work')
            if self._sealed and self._outstanding == 0:
                raise SealedError('the run is already complete')
            self._outstanding += 1
            self._admitted += 1

    def done(self):
        with self._cv:
            if self._outstanding == 0:
                raise RuntimeError('done() without a matching admit()')
            self._outstanding -= 1
            self._cv.notify_all()

    def seal(self):
        with self._cv:
            self._sealed = True
            self._cv.notify_all()

    def complete(self):
        with self._cv:
            return self._sealed and self._outstanding == 0

    def wait(self, timeout=None):
        with self._cv:
            return self._cv.wait_for(lambda: self._sealed and self._outstanding == 0, timeout)

    def snapshot(self):
        with self._cv:
            return {'admitted': self._admitted, 'outstanding': self._outstanding, 'sealed': self._sealed}
