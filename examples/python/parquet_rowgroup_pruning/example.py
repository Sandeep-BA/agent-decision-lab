"""Author: Sandeep Belgavi. Row-group statistics and clustering: count the bytes a filtered read actually pulls.

Synthetic data: book-store order lines (1,000,000 by default). The same rows are written sorted by
customer_id and in random order, then read with a filter through a file object that counts bytes.
Run: python example.py [rows]
"""
import io, json, random, sys
import pyarrow as pa, pyarrow.parquet as pq

RG = 50_000


def data(n):
    rng = random.Random(20261201)
    cust = [rng.randrange(0, 200_000) for _ in range(n)]
    amount = [rng.randrange(100, 50_000) for _ in range(n)]
    note = [f'order note {i % 977} for shelf {i % 53}' for i in range(n)]
    return cust, amount, note


class Counting(io.RawIOBase):
    def __init__(self, data):
        self.b, self.pos, self.read_bytes, self.reads = data, 0, 0, 0
    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.pos
    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else (self.pos + off if whence == 1 else len(self.b) + off)
        return self.pos
    def readinto(self, buf):
        chunk = self.b[self.pos:self.pos + len(buf)]
        buf[:len(chunk)] = chunk
        self.pos += len(chunk); self.read_bytes += len(chunk); self.reads += 1
        return len(chunk)


def build(order, cols):
    cust, amount, note = cols
    idx = list(range(len(cust)))
    if order == 'sorted':
        idx.sort(key=lambda i: cust[i])
    t = pa.table({'customer_id': [cust[i] for i in idx], 'amount': [amount[i] for i in idx], 'note': [note[i] for i in idx]})
    sink = io.BytesIO()
    pq.write_table(t, sink, row_group_size=RG, compression='zstd')
    return sink.getvalue()


def measure(data, lo, hi):
    md = pq.ParquetFile(io.BytesIO(data)).metadata
    overlapping = 0
    for g in range(md.num_row_groups):
        st = md.row_group(g).column(0).statistics
        if st.max >= lo and st.min <= hi:
            overlapping += 1
    f = Counting(data)
    table = pq.read_table(pa.PythonFile(f, mode='r'), filters=[('customer_id', '>=', lo), ('customer_id', '<=', hi)],
                          columns=['customer_id', 'amount'])
    return {'row_groups': md.num_row_groups, 'groups_whose_stats_overlap': overlapping,
            'rows_returned': table.num_rows, 'bytes_read': f.read_bytes, 'file_bytes': len(data)}


def run(n=1_000_000):
    cols = data(n)
    out = {'pyarrow': pa.__version__, 'python': sys.version.split()[0], 'rows': n, 'row_group_size': RG}
    files = {o: build(o, cols) for o in ('sorted', 'shuffled')}
    for label, (lo, hi) in {'narrow_1000_customers': (50_000, 50_999), 'single_customer': (123_456, 123_456)}.items():
        out[label] = {o: measure(files[o], lo, hi) for o in files}
    return out


if __name__ == '__main__':
    print(json.dumps(run(int(sys.argv[1]) if len(sys.argv) > 1 else 1_000_000), indent=1))
