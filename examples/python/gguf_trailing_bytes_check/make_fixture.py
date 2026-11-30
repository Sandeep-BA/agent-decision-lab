"""Author: Sandeep Belgavi. Write small synthetic GGUF v3 files (F32 tensors only) for the tests.
No model weights: the tensors are runs of 1.0. Layout follows ggml/docs/gguf.md."""
import struct

ALIGN = 32


def _s(text):
    b = text.encode("utf-8")
    return struct.pack("<Q", len(b)) + b


def write(path, template, tensors=(("a", 5), ("b", 3)), extra=b"", pad_tail=True):
    kv = [("general.architecture", 8, _s("llama")), ("general.alignment", 4, struct.pack("<I", ALIGN)),
          ("tokenizer.chat_template", 8, _s(template))]
    head = b"GGUF" + struct.pack("<IQQ", 3, len(tensors), len(kv))
    for key, t, val in kv:
        head += _s(key) + struct.pack("<I", t) + val
    offset, infos, data = 0, b"", b""
    for name, n in tensors:
        infos += _s(name) + struct.pack("<I", 1) + struct.pack("<Q", n) + struct.pack("<IQ", 0, offset)
        blob = struct.pack("<%df" % n, *([1.0] * n))
        pad = (ALIGN - len(blob) % ALIGN) % ALIGN
        data += blob + b"\0" * pad
        offset += len(blob) + pad
    if not pad_tail:  # some writers stop right after the last tensor's bytes
        data = data[: offset - pad]
    pre = head + infos
    pre += b"\0" * ((ALIGN - len(pre) % ALIGN) % ALIGN)
    with open(path, "wb") as f:
        f.write(pre + data + extra)
    return len(pre + data + extra)
