"""Ways to cut a CSV file into pieces, and which ones keep records whole. Author: Sandeep Belgavi.

RFC 4180 lets a quoted field contain CRLF, so one record can span several physical lines.
Anything that counts or cuts by line (wc -l, split -l, a byte-range reader that resyncs at the
next LF) then miscounts or tears records apart.
"""
import csv
import io
import random

FIELDS = 4


def generate(path, records=20000, seed=20261120):
    """Order export for Belgavi's Book Store; about 3 percent of notes span lines."""
    g = random.Random(seed)
    rows = [('order_id', 'isbn', 'qty', 'note')]
    multi = 0
    for i in range(1, records + 1):
        note = ''
        if g.random() < 0.03:
            note = 'Gift wrap, please.\nLeave with the front desk.' if g.random() < 0.7 else 'Line one\r\nLine two, with a comma\nLine three'
            multi += 1
        elif g.random() < 0.1:
            note = 'Deliver after 5 pm'
        rows.append((f'ORD-{i:05d}', f'978-0-00-{i % 999999:06d}-{i % 10}', str(1 + i % 3), note))
    with open(path, 'w', newline='', encoding='utf-8') as f:
        csv.writer(f, lineterminator='\r\n').writerows(rows)
    return multi


def parse(text):
    return list(csv.reader(io.StringIO(text, newline='')))


def bad(rows):
    return [r for r in rows if len(r) != FIELDS or not r[0].startswith('ORD-')]


def by_lines(data, lines_per_piece):
    """What split -l does: cut after every n LF bytes, then parse each piece alone."""
    lines = data.split(b'\n')
    total, broken, first = 0, 0, None
    for i in range(0, len(lines), lines_per_piece):
        piece = b'\n'.join(lines[i:i + lines_per_piece]) + (b'\n' if i + lines_per_piece < len(lines) else b'')
        rows = parse(piece.decode('utf-8'))[1 if i == 0 else 0:]
        b = bad(rows)
        total += len(rows); broken += len(b); first = first or (b[0] if b else None)
    return {'rows': total, 'malformed_or_misaligned': broken, 'first_bad_row': first}


def ranges(size, workers):
    step = size // workers
    return [(k * step, size if k == workers - 1 else (k + 1) * step) for k in range(workers)]


def by_bytes_resync_at_lf(data, workers):
    """A parallel reader: each worker seeks to its offset and starts after the next LF."""
    total, broken = 0, 0
    for k, (a, b) in enumerate(ranges(len(data), workers)):
        start = a if k == 0 else data.index(b'\n', a) + 1
        end = b if b == len(data) else data.index(b'\n', b) + 1
        rows = parse(data[start:end].decode('utf-8'))[1 if k == 0 else 0:]
        total += len(rows); broken += len(bad(rows))
    return {'rows': total, 'malformed_or_misaligned': broken}


def record_boundaries(data):
    """One sequential pass tracking quote parity: offsets where a record ends outside quotes."""
    out, quoted = [], False
    for i, byte in enumerate(data):
        if byte == 0x22:
            quoted = not quoted  # a doubled quote flips twice, so parity stays right
        elif byte == 0x0A and not quoted:
            out.append(i + 1)
    return out


def by_bytes_at_record_boundaries(data, workers):
    """Split at the first record boundary at or after each worker's offset."""
    ends = record_boundaries(data)
    cuts = [0]
    for a, _ in ranges(len(data), workers)[1:]:
        cuts.append(next(e for e in ends if e >= a))
    cuts.append(len(data))
    total, broken = 0, 0
    for k in range(workers):
        rows = parse(data[cuts[k]:cuts[k + 1]].decode('utf-8'))[1 if k == 0 else 0:]
        total += len(rows); broken += len(bad(rows))
    return {'rows': total, 'malformed_or_misaligned': broken}
