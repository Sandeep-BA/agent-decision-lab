"""Compare two probe outputs. Author: Sandeep Belgavi. Usage: python compare.py old.json new.json"""
import json
import sys

a, b = (json.load(open(p, encoding="utf-8")) for p in sys.argv[1:3])
print(f"{a['version']} vs {b['version']}: {a['documents']} documents, {a['characters']} characters")
for name, x in a["tokenizers"].items():
    y = b["tokenizers"][name]
    diff = [k for k in x["short_ids"] if x["short_ids"][k] != y["short_ids"][k]]
    print(f"{name}: tokens {x['tokens']}, documents identical {x['ids_sha256'] == y['ids_sha256']}, short strings differing {diff or 'none'}, "
          f"first pass {x['first_pass_ms']} -> {y['first_pass_ms']} ms, second pass {x['second_pass_ms']} -> {y['second_pass_ms']} ms")
for call, r in a["api"].items():
    print(f"{call}: {r} | {b['api'][call]}")
print("saved format", a["saved_format"], "->", b["saved_format"])
