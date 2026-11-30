"""Bits-per-weight arithmetic for fitting a quantized model and its KV cache into a VRAM budget.

Author: Sandeep Belgavi. Companion to
https://aicassindra.com/blogs/gpu/llama_cpp_1_1_target_size_quantization.html

Everything here is calculation, not measurement, except `mix` on a real GGUF file, which reads the
tensor table of a file on disk and reports the bits per weight it actually uses.
Usage:
  python budget.py                 # worked example for the Qwen2.5-7B-Instruct shape in fixtures.json
  python budget.py mix FILE.gguf   # per-type share of a real GGUF file
"""
import json
import struct
import sys
from pathlib import Path

GIB = 1024 ** 3
# (elements per block, bytes per block) from ggml-common.h at llama.cpp v1.1.0
BLOCKS = {"F32": (1, 4), "F16": (1, 2), "BF16": (1, 2), "Q8_0": (32, 34), "Q6_K": (256, 210), "Q5_K": (256, 176),
          "Q5_0": (32, 22), "Q4_K": (256, 144), "Q4_0": (32, 18), "IQ4_XS": (256, 136), "Q3_K": (256, 110),
          "IQ3_S": (256, 110), "Q2_K": (256, 84), "IQ2_XS": (256, 74), "IQ1_M": (256, 56)}
TYPE_IDS = {0: "F32", 1: "F16", 30: "BF16", 8: "Q8_0", 14: "Q6_K", 13: "Q5_K", 6: "Q5_0", 12: "Q4_K", 2: "Q4_0",
            23: "IQ4_XS", 11: "Q3_K", 21: "IQ3_S", 10: "Q2_K", 17: "IQ2_XS", 29: "IQ1_M"}


def bpw(t):
    n, b = BLOCKS[t]
    return b * 8 / n


def params(cfg):
    """Weight counts by group for a Llama-style decoder (no biases counted; Qwen2 q/k/v biases are tiny)."""
    h, layers, ff, vocab = cfg["hidden_size"], cfg["num_hidden_layers"], cfg["intermediate_size"], cfg["vocab_size"]
    head = h // cfg["num_attention_heads"]
    kv = cfg["num_key_value_heads"] * head
    attn = h * h + 2 * h * kv + h * h
    ffn = 3 * h * ff
    groups = {"token_embd": vocab * h, "attention": layers * attn, "ffn": layers * ffn,
              "output": 0 if cfg.get("tie_word_embeddings") else vocab * h}
    groups["total"] = sum(groups.values())
    return groups


def kv_cache_bytes(cfg, ctx, bytes_per_element=2.0, sequences=1):
    head = cfg["hidden_size"] // cfg["num_attention_heads"]
    return 2 * cfg["num_hidden_layers"] * cfg["num_key_value_heads"] * head * ctx * bytes_per_element * sequences


def size_bytes(n_weights, avg_bpw):
    return n_weights * avg_bpw / 8


def target_bpw(n_weights, file_bytes):
    return file_bytes * 8 / n_weights


def two_type_mix(target, low, high):
    """Share of weights at `high` so that the average is `target` (0..1), for a two-type mix."""
    lo, hi = bpw(low), bpw(high)
    if not lo <= target <= hi:
        raise ValueError(f"target {target:.3f} bpw is outside {low}..{high} ({lo:.4f}..{hi:.4f})")
    return (target - lo) / (hi - lo)


def mix(path):
    """Element count and bytes per ggml type in a real GGUF file (reads the header only)."""
    def take(f, fmt):
        return struct.unpack(fmt, f.read(struct.calcsize(fmt)))[0]

    def string(f):
        return f.read(take(f, "<Q")).decode("utf-8", "replace")

    scalar = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 4, 7: 1, 10: 8, 11: 8, 12: 8}
    with open(path, "rb") as f:
        if f.read(4) != b"GGUF":
            raise ValueError("not a GGUF file")
        take(f, "<I")
        n_t, n_kv = take(f, "<Q"), take(f, "<Q")
        for _ in range(n_kv):
            string(f)
            t = take(f, "<I")
            if t == 8:
                string(f)
            elif t == 9:
                it, n = take(f, "<I"), take(f, "<Q")
                if it == 8:
                    for _ in range(n):
                        string(f)
                else:
                    f.seek(n * scalar[it], 1)
            else:
                f.seek(scalar[t], 1)
        out = {}
        for _ in range(n_t):
            string(f)
            dims = [take(f, "<Q") for _ in range(take(f, "<I"))]
            t, _ = take(f, "<I"), take(f, "<Q")
            name = TYPE_IDS.get(t, f"type{t}")
            el = 1
            for d in dims:
                el *= d
            n, b = BLOCKS.get(name, (1, 0))
            row = out.setdefault(name, {"elements": 0, "bytes": 0})
            row["elements"] += el
            row["bytes"] += el // n * b
    total_el = sum(r["elements"] for r in out.values())
    total_b = sum(r["bytes"] for r in out.values())
    return {"types": out, "elements": total_el, "tensor_bytes": total_b, "average_bpw": round(total_b * 8 / total_el, 4)}


def worked_example(fx):
    cfg = fx["config"]
    p = params(cfg)
    kv = kv_cache_bytes(cfg, fx["context"], fx["kv_bytes_per_element"])
    budget = fx["vram_gib"] * GIB - kv - fx["runtime_overhead_gib"] * GIB
    need = target_bpw(p["total"], budget)
    return {
        "weights": p,
        "type_bpw": {t: round(bpw(t), 4) for t in ("Q2_K", "Q3_K", "IQ4_XS", "Q4_K", "Q5_K", "Q6_K", "Q8_0", "F16")},
        "uniform_size_gib": {t: round(size_bytes(p["total"], bpw(t)) / GIB, 2) for t in ("Q3_K", "Q4_K", "Q5_K", "Q6_K", "Q8_0", "F16")},
        "kv_cache_gib": round(kv / GIB, 3),
        "weight_budget_gib": round(budget / GIB, 3),
        "target_bpw_for_budget": round(need, 4),
        "share_at_Q6_K_over_Q5_K": round(two_type_mix(need, "Q5_K", "Q6_K"), 4) if bpw("Q5_K") <= need <= bpw("Q6_K") else None,
        "kv_cache_gib_at_32768": round(kv_cache_bytes(cfg, 32768, fx["kv_bytes_per_element"]) / GIB, 3),
    }


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "mix":
        print(json.dumps(mix(sys.argv[2]), indent=2))
    else:
        fx = json.loads(Path(__file__).with_name("fixtures.json").read_text(encoding="utf-8"))
        print(json.dumps(worked_example(fx), indent=2))
