"""Model of the ae.c file-event array growth and accessor bounds. Author: Sandeep Belgavi."""
INITIAL_EVENT = 1024
AE_NONE, AE_READABLE = 0, 1


class EventLoop:
    def __init__(self, setsize, fixed):
        self.setsize, self.fixed = setsize, fixed
        self.nevents = min(setsize, INITIAL_EVENT)
        self.masks = [AE_NONE] * self.nevents
        self.out_of_bounds = []

    def get_file_events(self, fd, stray):
        bound = self.nevents if self.fixed else self.setsize
        if fd >= bound:
            return AE_NONE
        if fd >= self.nevents:
            self.out_of_bounds.append(fd)
            return stray
        return self.masks[fd]

    def create_file_event(self, fd, mask):
        if fd >= self.setsize:
            raise ValueError("fd beyond setsize")
        if fd >= self.nevents:
            new = max(self.nevents * 2, fd + 1)
            new = min(new, self.setsize)
            self.masks += [AE_NONE] * (new - self.nevents)
            self.nevents = new
        self.masks[fd] |= mask

    def accept_tls(self, fd, stray=AE_NONE):
        """TLS asks for the current mask first and only registers the read event if it looks absent."""
        if not self.get_file_events(fd, stray) & AE_READABLE:
            self.create_file_event(fd, AE_READABLE)
            return "registered"
        return "never_read"


def connect(n, setsize=10128, fixed=False, stray=AE_NONE, first_fd=0):
    loop = EventLoop(setsize, fixed)
    results = {fd: loop.accept_tls(fd, stray) for fd in range(first_fd, first_fd + n)}
    return loop, results
