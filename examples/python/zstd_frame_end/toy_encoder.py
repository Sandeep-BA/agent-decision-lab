"""A toy block encoder that shows the finish-loop contract. Author: Sandeep Belgavi.

Not zstd. Data is cut into blocks of BLOCK bytes; each block has a one-byte
header saying whether it is the last. Like a real streaming compressor, the
encoder keeps the most recent full block in its context until it knows more
input is coming, so when input ends exactly on a block boundary, the first end
call can only write that block and must be called again to write the final
marker. The only claim about zstd is the shape of that contract.
"""
BLOCK = 128 * 1024
NOT_LAST, LAST = b"\x00", b"\x01"


class TruncatedSource(ValueError):
    pass


class Encoder:
    def __init__(self, block=BLOCK):
        self.block, self.pending, self.out, self.closed = block, b"", bytearray(), False

    def write(self, data):
        self.pending += data
        while len(self.pending) > self.block:
            self._emit(self.pending[:self.block], last=False)
            self.pending = self.pending[self.block:]

    def _emit(self, chunk, last):
        self.out += (LAST if last else NOT_LAST) + len(chunk).to_bytes(4, "big") + chunk

    def end(self):
        """Return the number of steps still needed; 0 means the frame is complete."""
        if self.closed:
            return 0
        if len(self.pending) == self.block:
            self._emit(self.pending, last=False)
            self.pending = b""
            return 1
        self._emit(self.pending, last=True)
        self.pending, self.closed = b"", True
        return 0

    def flush(self):
        """Flush has nothing to do with ending a frame: it reports success."""
        return 0


def encode_single_end_then_flush(data, block=BLOCK):
    """The bug: one end call, result ignored, then flush until it reports success."""
    e = Encoder(block)
    e.write(data)
    e.end()
    while e.flush() != 0:
        pass
    return bytes(e.out)


def encode_end_loop(data, block=BLOCK):
    """The fix: call end until it reports the frame is complete."""
    e = Encoder(block)
    e.write(data)
    while e.end() != 0:
        pass
    return bytes(e.out)


def decode(frame):
    out, i = bytearray(), 0
    while i < len(frame):
        last, size = frame[i:i + 1] == LAST, int.from_bytes(frame[i + 1:i + 5], "big")
        out += frame[i + 5:i + 5 + size]
        i += 5 + size
        if last:
            if i != len(frame):
                raise ValueError("data after last block")
            return bytes(out)
    raise TruncatedSource("Truncated source")
