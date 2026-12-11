"""Original probe: a reader that verifies a digest only at EOF, consumed by a tar extractor that stops at
the end-of-archive marker. Author: Sandeep Belgavi. Original code illustrating the mechanism fixed in Flux
source-controller pull request 2262; the padding after the end marker is this example's construction to make
the unread tail large enough to see with Python's 128 KiB gzip read buffer."""
import gzip, hashlib, io, json, tarfile

class VerifyingReader(io.RawIOBase):
    """Hashes everything read and compares with the expected digest when the source hits EOF."""
    def __init__(self, data: bytes, expected: str):
        self.src = io.BytesIO(data); self.h = hashlib.sha256(); self.expected = expected
        self.read_bytes = 0; self.verified = None
    def readable(self): return True
    def readinto(self, b):
        n = self.src.readinto(b)
        if n:
            self.h.update(b[:n]); self.read_bytes += n
        elif self.verified is None:
            self.verified = self.h.hexdigest() == self.expected
            if not self.verified:
                raise IOError("digest mismatch at EOF")
        return n

PAD = 1048576  # 1 MiB of zero bytes after the end-of-archive marker; a tar reader never needs to read them

def layer(text: str, level: int = 0) -> bytes:
    tb = io.BytesIO()
    with tarfile.open(fileobj=tb, mode="w", format=tarfile.USTAR_FORMAT) as t:
        data = text.encode(); info = tarfile.TarInfo("catalog/prices.json"); info.size = len(data)
        t.addfile(info, io.BytesIO(data))
    gz = io.BytesIO()
    with gzip.GzipFile(fileobj=gz, mode="wb", compresslevel=level, mtime=0) as g:
        g.write(tb.getvalue() + b"\0" * PAD)
    return gz.getvalue()

expected_layer = layer('{"BK-2207": 450}\n')
served_layer = layer('{"BK-2207": 045}\n')
assert len(expected_layer) == len(served_layer)
expected_digest = hashlib.sha256(expected_layer).hexdigest()

def extract(served: bytes, drain: bool):
    r = VerifyingReader(served, expected_digest)
    buf = io.BufferedReader(r, buffer_size=4096)
    out = {}
    try:
        with tarfile.open(fileobj=gzip.GzipFile(fileobj=buf, mode="rb"), mode="r|") as t:
            for m in t:
                out[m.name] = t.extractfile(m).read().decode()
        status = "extracted"
        if drain:
            while buf.read(65536):
                pass
            status = "extracted and drained"
    except IOError as e:
        status = "failed: " + str(e)
    return {"status": status, "verified": r.verified, "bytes_read": r.read_bytes, "layer_bytes": len(served), "files": out}

def report():
    rows = {}
    for name, served in (("matching", expected_layer), ("tampered", served_layer)):
        for drain in (False, True):
            rows[f"{name}, drain={drain}"] = extract(served, drain)
    tar_len = len(gzip.decompress(expected_layer)) - PAD
    rows["_sizes"] = {"tar_bytes": tar_len, "zero_padding_after_end_marker": PAD, "gzip_bytes": len(expected_layer)}
    return rows

if __name__ == "__main__":
    print(json.dumps(report(), indent=1))
