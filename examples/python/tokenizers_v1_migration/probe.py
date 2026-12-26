"""Compare token ids, removed API and encode time between tokenizers 0.23 and 1.x. Author: Sandeep Belgavi.

Usage: python probe.py TOKENIZER_DIR out.json    (run once per version, then: python compare.py a.json b.json)
The text is every README.md under examples/ in this repository, plus 19 short multilingual strings.
"""
import importlib.metadata as md
import json
import sys
import time
from hashlib import sha256
from pathlib import Path

import tokenizers
from tokenizers import Tokenizer

VERSION = md.version("tokenizers")
V1 = int(VERSION.split(".")[0]) >= 1
FILES = ["openai-community_gpt2", "Qwen_Qwen3-0.6B", "google-bert_bert-base-uncased", "google-t5_t5-small", "FacebookAI_xlm-roberta-base"]
SHORT = {"ascii": "Refund CASE-2801 was approved on 26 December 2026.", "spaces": "  two  spaces\tand a tab\n\nnew line ", "accents": "Crème brûlée, naïve, Ångström",
         "emoji": "Done \U0001F44D\U0001F3FD family \U0001F468\u200d\U0001F469\u200d\U0001F467", "hindi": "पुस्तक वापस की गई", "kannada": "ಪುಸ್ತಕ ಮರಳಿಸಲಾಗಿದೆ",
         "tamil": "புத்தகம் திரும்ப வந்தது", "telugu": "పుస్తకం తిరిగి వచ్చింది", "thai": "คืนหนังสือแล้ว", "hebrew": "הספר הוחזר", "special": "<|endoftext|> [SEP] </s>",
         "code": "def f(x): return x[::-1]  # reverse", "digits": "1234567890 12,345.67", "nfd": "Cafe\u0301", "zwj": "a\u200db\u00a0c", "braille": "\u2803\u2815\u2815\u2805",
         "myanmar": "စာအုပ်ပြန်ပေး", "newa": "\U00011425\U00011438\U00011433\U0001141F\U0001140E", "cree": "ᒪᓯᓇᐃᑲᐣ"}


def attempt(fn):
    try:
        return "ok " + repr(fn())[:80]
    except Exception as e:
        return f"{type(e).__name__}: {e}"[:150]


def main(folder, out):
    if V1:
        tokenizers.set_max_threads(1)
    if sys.platform == "win32":   # one core, so the scheduler cannot move the process mid-run
        import ctypes
        k = ctypes.WinDLL("kernel32")
        k.GetCurrentProcess.restype = ctypes.c_void_p
        k.SetProcessAffinityMask.argtypes = (ctypes.c_void_p, ctypes.c_size_t)
        k.SetProcessAffinityMask(k.GetCurrentProcess(), 4)
    root = Path(__file__).resolve().parents[2]
    docs = [p.read_text(encoding="utf-8") for p in sorted(root.glob("*/*/README.md")) if p.parent.name != Path(__file__).parent.name]
    res = {"version": VERSION, "documents": len(docs), "characters": sum(map(len, docs)), "tokenizers": {}, "api": {}}
    for name in FILES:
        path = str(Path(folder) / f"{name}.json")
        fresh = lambda: (Tokenizer.from_file(path).compile() if V1 else Tokenizer.from_file(path))
        first, later = [], []
        for _ in range(3):
            enc = fresh()
            for bucket in (first, later):       # first pass over unseen text, then the same text again
                t = time.perf_counter()
                ids = [enc.encode(d).ids for d in docs]
                bucket.append((time.perf_counter() - t) * 1e3)
        res["tokenizers"][name] = {"tokens": sum(map(len, ids)), "ids_sha256": sha256(json.dumps(ids).encode()).hexdigest(),
                                   "short_ids": {k: list(enc.encode(s).ids) for k, s in SHORT.items()},
                                   "first_pass_ms": round(sorted(first)[1], 1), "second_pass_ms": round(sorted(later)[1], 1)}
    tok = Tokenizer.from_file(str(Path(folder) / "openai-community_gpt2.json"))
    enc = tok.compile() if V1 else tok
    calls = {"tokenizer.encode(text)": lambda: tok.encode("hi").ids, "encoding.offsets": lambda: enc.encode("hi there").offsets,
             "encoding.tokens": lambda: enc.encode("hi there").tokens, "encoding.word_ids": lambda: enc.encode("hi there").word_ids,
             "encode(a, b)": lambda: enc.encode("a", "b").ids, "encode((a, b))": lambda: enc.encode(("a", "b")).ids,
             "decode_batch": lambda: enc.decode_batch([[72]]), "enable_truncation": lambda: tok.enable_truncation(8, stride=2),
             "enable_padding": lambda: tok.enable_padding(), "import tokenizers.trainers": lambda: __import__("tokenizers.trainers") and "imported"}
    res["api"] = {k: attempt(f) for k, f in calls.items()}
    text = Tokenizer.from_file(str(Path(folder) / "openai-community_gpt2.json")).to_str()
    res["saved_format"] = json.loads(text)["version"]
    Path(out).with_suffix(".tokenizer").write_text(text, encoding="utf-8")
    Path(out).write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
