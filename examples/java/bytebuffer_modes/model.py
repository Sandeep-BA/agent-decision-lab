"""Byte-level model of java.nio.ByteBuffer read and write modes, used by the interactive lab.

Author: Sandeep Belgavi. Companion to *Java ByteBuffer Position, Limit and flip: The Read-Write Mode Bugs*.
`Buf` follows the documented ByteBuffer rules (put, get, flip, clear, compact). ReaderSim.java runs
the same reader on a real ByteBuffer; test_model.py compares both. Standard library only.
"""
import json
import sys

STREAM = b'CASE-1502 ok;CASE-1503 ok;CASE-1504 ok;'
RECORDS = ['CASE-1502 ok', 'CASE-1503 ok', 'CASE-1504 ok']
MESSAGE = b'CASE-1501 refund approved'
DEFAULTS = {'capacity': 16, 'chunk': 7, 'prep': 'compact', 'flip': 'yes', 'writeMax': 10, 'writeMode': 'loop'}


class Overflow(Exception):
    pass


class Buf:
    def __init__(self, cap):
        self.data = bytearray(cap)
        self.cap, self.pos, self.lim = cap, 0, cap

    def state(self):
        return f'pos={self.pos} lim={self.lim} rem={self.lim - self.pos}'

    def put(self, b):
        if len(b) > self.lim - self.pos:
            raise Overflow(f'put of {len(b)} bytes with {self.lim - self.pos} remaining')
        self.data[self.pos:self.pos + len(b)] = b
        self.pos += len(b)

    def flip(self):
        self.lim, self.pos = self.pos, 0

    def clear(self):
        self.pos, self.lim = 0, self.cap

    def compact(self):
        rest = self.data[self.pos:self.lim]
        self.data[0:len(rest)] = rest
        self.pos, self.lim = len(rest), self.cap


def _int(p, k, lo, hi):
    v = p[k]
    if not isinstance(v, int) or isinstance(v, bool) or not lo <= v <= hi:
        raise ValueError(f'{k} must be an integer from {lo} to {hi}')
    return v


def run(inp=None):
    p = dict(DEFAULTS, **(inp or {}))
    cap, chunk, wmax = _int(p, 'capacity', 8, 64), _int(p, 'chunk', 1, 16), _int(p, 'writeMax', 1, 32)
    if p['prep'] not in ('compact', 'clear', 'none'):
        raise ValueError('prep must be compact, clear or none')
    if p['flip'] not in ('yes', 'no'):
        raise ValueError('flip must be yes or no')
    if p['writeMode'] not in ('loop', 'single'):
        raise ValueError('writeMode must be loop or single')
    trace = []

    def event(kind, detail):
        trace.append({'step': len(trace) + 1, 'kind': kind, 'detail': detail})

    event('setup', f"Capacity {cap}, network read size {chunk}, after parsing: {p['prep']}, flip before parsing: {p['flip']}, "
                   f"channel accepts {wmax} bytes per write, write mode: {p['writeMode']}. Stream of {len(STREAM)} bytes, 3 records ending in ';'.")
    # ---------------- reader ----------------
    b = Buf(cap)
    sent = 0
    parsed, error = [], None
    reads = 0
    while sent < len(STREAM) and error is None and reads < 60:
        room = b.lim - b.pos
        if room == 0:
            error = 'no room for the next read: the buffer is full of unread or stale bytes'
            event('read_stalled', f'{b.state()}; {error}')
            break
        n = min(chunk, len(STREAM) - sent, room)
        b.put(STREAM[sent:sent + n])
        sent += n
        reads += 1
        if p['flip'] == 'yes':
            b.flip()
        # parse complete records between position and limit
        got = []
        while True:
            window = bytes(b.data[b.pos:b.lim])
            k = window.find(b';')
            if k < 0:
                break
            got.append(window[:k].decode('ascii', 'replace'))
            b.pos += k + 1
        parsed += got
        before = b.state()
        if p['prep'] == 'compact':
            b.compact()
        elif p['prep'] == 'clear':
            b.clear()
        event('read_' + str(reads), f"read {n} bytes ({sent}/{len(STREAM)}); parsed {got if got else 'nothing'}; {before}; after {p['prep']}: {b.state()}")
    good = [r for r in parsed if r in RECORDS]
    corrupted = [r for r in parsed if r not in RECORDS]
    missing = [r for r in RECORDS if r not in good]
    # ---------------- writer ----------------
    w = Buf(32)  # writer buffer: allocate(32), as in ByteBufferProbe.java
    delivered = garbage = 0
    write_note = ''
    try:
        w.put(MESSAGE)
        if p['flip'] == 'yes':
            w.flip()
        calls = 0
        out = bytearray()
        while w.lim - w.pos > 0:
            n = min(wmax, w.lim - w.pos)
            out += w.data[w.pos:w.pos + n]
            w.pos += n
            calls += 1
            if p['writeMode'] == 'single':
                break
        garbage = out.count(b'\x00')
        delivered = len(out) - garbage
        write_note = f'{calls} write call(s) sent {len(out)} bytes ({garbage} zero bytes); {w.lim - w.pos} bytes left unsent'
    except Overflow as e:
        write_note = 'BufferOverflowException: ' + str(e)
    event('write', write_note)
    lost_msg = len(MESSAGE) - delivered
    bad = bool(corrupted or missing or error or lost_msg or garbage)
    outcome = ('reader stalled' if error else 'records corrupted' if corrupted else 'records lost' if missing
               else 'write garbage' if garbage else 'message truncated' if lost_msg else 'all bytes accounted for')
    event('result', f'Records parsed correctly {len(good)} of 3, corrupted {len(corrupted)}, missing {len(missing)}; '
                    f'message bytes delivered {delivered} of {len(MESSAGE)}, zero bytes sent {garbage}.')
    return {'outcome': outcome, 'bad': bad, 'records_ok': len(good), 'corrupted': corrupted, 'missing': len(missing),
            'reader_error': error, 'reads': reads, 'delivered': delivered, 'garbage': garbage, 'trace': trace}


def vectors():
    out = []
    for cap in (8, 12, 16, 24, 32):
        for chunk in (3, 5, 7, 13):
            for prep in ('compact', 'clear', 'none'):
                for flip in ('yes', 'no'):
                    for wmax, mode in ((10, 'loop'), (10, 'single'), (32, 'single')):
                        inp = {'capacity': cap, 'chunk': chunk, 'prep': prep, 'flip': flip, 'writeMax': wmax, 'writeMode': mode}
                        r = run(inp)
                        out.append({'input': inp, 'outcome': r['outcome'], 'records_ok': r['records_ok'], 'corrupted': r['corrupted'],
                                    'reader_error': bool(r['reader_error']), 'delivered': r['delivered'], 'garbage': r['garbage']})
    return out


if __name__ == '__main__':
    if sys.argv[1:] == ['--vectors']:
        json.dump(vectors(), sys.stdout, indent=1)
        sys.stdout.write('\n')
    else:
        for inp in ({}, {'prep': 'clear'}, {'prep': 'none'}, {'flip': 'no'}, {'writeMode': 'single'}, {'capacity': 8}, {'capacity': 32, 'flip': 'no'}):
            r = run(inp)
            print(f"{json.dumps(inp):34} {r['outcome']:24} ok={r['records_ok']} corrupted={len(r['corrupted'])} delivered={r['delivered']} zeros={r['garbage']}")
