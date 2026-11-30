"""Static GGUF layout check: where tensor data should end versus the file size, plus the chat template.
Author: Sandeep Belgavi. Reads only the header, metadata and tensor table; never loads or runs the model.
Usage: python gguf_check.py FILE [--template-ref REF.jinja]
Companion to https://aicassindra.com/blogs/security/gguf_trailing_payload_chat_template_audit.html
"""
import hashlib, json, struct, sys

# ggml type id -> (block size in elements, bytes per block), from ggml-common.h at llama.cpp v1.1.0;
# the test compares it with gguf-py when that package is installed. Q8_1 is left out: it is a
# runtime-only type, and gguf-py 0.19.0 and ggml-common.h at v1.1.0 disagree on its size.
GGML_TYPES = {
    0: ("F32", 1, 4), 1: ("F16", 1, 2), 2: ("Q4_0", 32, 18), 3: ("Q4_1", 32, 20),
    6: ("Q5_0", 32, 22), 7: ("Q5_1", 32, 24), 8: ("Q8_0", 32, 34),
    10: ("Q2_K", 256, 84), 11: ("Q3_K", 256, 110), 12: ("Q4_K", 256, 144), 13: ("Q5_K", 256, 176),
    14: ("Q6_K", 256, 210), 15: ("Q8_K", 256, 292), 16: ("IQ2_XXS", 256, 66), 17: ("IQ2_XS", 256, 74),
    18: ("IQ3_XXS", 256, 98), 19: ("IQ1_S", 256, 50), 20: ("IQ4_NL", 32, 18), 21: ("IQ3_S", 256, 110),
    22: ("IQ2_S", 256, 82), 23: ("IQ4_XS", 256, 136), 24: ("I8", 1, 1), 25: ("I16", 1, 2),
    26: ("I32", 1, 4), 27: ("I64", 1, 8), 28: ("F64", 1, 8), 29: ("IQ1_M", 256, 56), 30: ("BF16", 1, 2),
}
SCALAR = {0: "<B", 1: "<b", 2: "<H", 3: "<h", 4: "<I", 5: "<i", 6: "<f", 7: "<?", 10: "<Q", 11: "<q", 12: "<d"}


class Reader:
    def __init__(self, f):
        self.f = f

    def take(self, fmt):
        n = struct.calcsize(fmt)
        b = self.f.read(n)
        if len(b) != n:
            raise ValueError("file ends inside the header")
        return struct.unpack(fmt, b)[0]

    def string(self):
        n = self.take("<Q")
        if n > 1 << 26:
            raise ValueError("implausible string length %d" % n)
        return self.f.read(n).decode("utf-8", errors="replace")

    def value(self, t):
        if t in SCALAR:
            return self.take(SCALAR[t])
        if t == 8:
            return self.string()
        if t == 9:
            it, n = self.take("<I"), self.take("<Q")
            if it == 8:
                for _ in range(n):
                    self.string()
            else:
                self.f.seek(n * struct.calcsize(SCALAR[it]), 1)
            return "[array of %d]" % n
        raise ValueError("unknown metadata type %d" % t)


def inspect(path):
    with open(path, "rb") as f:
        r = Reader(f)
        if f.read(4) != b"GGUF":
            raise ValueError("not a GGUF file")
        version, n_tensors, n_kv = r.take("<I"), r.take("<Q"), r.take("<Q")
        meta = {}
        for _ in range(n_kv):
            key = r.string()
            meta[key] = r.value(r.take("<I"))
        tensors = []
        for _ in range(n_tensors):
            name = r.string()
            dims = [r.take("<Q") for _ in range(r.take("<I"))]
            ttype, offset = r.take("<I"), r.take("<Q")
            if ttype not in GGML_TYPES:
                raise ValueError("tensor %s has unknown type %d" % (name, ttype))
            _, blk, bpb = GGML_TYPES[ttype]
            elems = 1
            for d in dims:
                elems *= d
            if elems % blk:
                raise ValueError("tensor %s is not a whole number of blocks" % name)
            tensors.append((name, offset, elems // blk * bpb))
        align = int(meta.get("general.alignment", 32))
        pos = f.tell()
        data_start = pos + (align - pos % align) % align
        f.seek(0, 2)
        size = f.tell()
    data_end = data_start + max((o + n for _, o, n in tensors), default=0)
    trailing = size - data_end
    template = meta.get("tokenizer.chat_template")
    findings = []
    if trailing < 0:
        findings.append("file is shorter than its tensor table says (truncated download)")
    elif trailing >= align:
        findings.append("%d bytes after the last tensor; at most %d bytes of padding are expected" % (trailing, align - 1))
    return {
        "version": version, "tensors": n_tensors, "metadata_keys": n_kv, "alignment": align,
        "data_start": data_start, "data_end": data_end, "file_size": size, "trailing_bytes": trailing,
        "chat_template_sha256": hashlib.sha256(template.encode()).hexdigest() if isinstance(template, str) else None,
        "findings": findings, "template": template,
    }


if __name__ == "__main__":
    res = inspect(sys.argv[1])
    if "--template-ref" in sys.argv:
        ref = open(sys.argv[sys.argv.index("--template-ref") + 1], encoding="utf-8").read()
        if res["template"] != ref:
            res["findings"].append("chat template differs from the reference template")
    res.pop("template")
    print(json.dumps(res, indent=2))
    sys.exit(1 if res["findings"] else 0)
