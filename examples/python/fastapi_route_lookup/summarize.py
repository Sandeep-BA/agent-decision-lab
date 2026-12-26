"""Combine three probe runs per version into measured.json. Author: Sandeep Belgavi. Usage: python summarize.py DIR"""
import json
import statistics
import sys
from pathlib import Path

base = Path(sys.argv[1])
runs = {v: [json.loads((base / f"m_{v}.{i}.json").read_text()) for i in (1, 2, 3)] for v in (4, 5)}
answers = [r["answers"] for v in runs for r in runs[v]]
out = {"answers_identical": all(a == answers[0] for a in answers), "answers_compared": sum(len(x) for x in answers[0].values()), "versions": {}}
for v, rs in runs.items():
    table = {}
    for shape in rs[0]["timing_us"]:
        row = {"first_request_ms": statistics.median(r["timing_us"][shape]["first_request_ms"] for r in rs)}
        for k in ("early", "late", "missing", "missing_in_group"):
            medians = [r["timing_us"][shape][k]["median"] for r in rs]
            row[k] = {"median_us": statistics.median(medians), "min_us": min(medians), "max_us": max(medians)}
        table[shape] = row
    out["versions"][rs[0]["fastapi"]] = {"starlette": rs[0]["starlette"], "python": rs[0]["python"], "routes": rs[0]["routes"], "timing": table}
out["answers"] = answers[0]
Path("measured.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
a, b = out["versions"].values()
for shape in a["timing"]:
    print(shape, "first", a["timing"][shape]["first_request_ms"], b["timing"][shape]["first_request_ms"],
          *[f"{k} {a['timing'][shape][k]} -> {b['timing'][shape][k]}" for k in ("early", "late", "missing", "missing_in_group")], sep="\n   ")
print("answers identical", out["answers_identical"], out["answers_compared"])
