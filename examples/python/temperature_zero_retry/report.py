"""Summarise recorded.json. Author: Sandeep Belgavi. Usage: python report.py"""
import json
from collections import defaultdict
from pathlib import Path

from tasks import TASKS, clean, correct, problems

STRATEGIES = ("same request", "new seed", "temperature 0.7", "send the error")


def load():
    return json.loads((Path(__file__).parent / "recorded.json").read_text(encoding="utf-8"))


def table(data):
    rows = defaultdict(lambda: defaultdict(lambda: {"failed": 0, "attempts": 0, "same text": 0, "valid": 0, "correct": 0}))
    for run in data["runs"]:
        for s in STRATEGIES if run["problems"] else ():
            for model in (run["model"], "all"):
                r, answers = rows[model][s], run["retries"][s]
                r["failed"] += 1
                r["attempts"] += len(answers)
                r["same text"] += sum(a == run["first"] for a in answers)
                r["valid"] += not problems(answers[-1], TASKS[run["task"]])
                r["correct"] += correct(answers[-1], TASKS[run["task"]])
    return rows


def single_steps(data):
    """[failed, valid, correct] after one step without a retry loop."""
    out = {"clean in code": [0, 0, 0], "schema, one call": [0, 0, 0]}
    for run in data["runs"]:
        if run["problems"]:
            for name, answer in (("clean in code", clean(run["first"])), ("schema, one call", run["schema"])):
                o, t = out[name], TASKS[run["task"]]
                o[0] += 1
                o[1] += not problems(answer, t)
                o[2] += correct(answer, t)
    return out


def first_answers(data):
    out = defaultdict(lambda: [0, 0, 0])
    for run in data["runs"]:
        o = out[run["model"]]
        o[0] += 1
        o[1] += not run["problems"]
        o[2] += correct(run["first"], TASKS[run["task"]])
    return dict(out)


if __name__ == "__main__":
    d = load()
    print("ollama", d["ollama"], "| first answers [tasks, valid, correct]", first_answers(d))
    print("one step [failed, valid, correct]", single_steps(d))
    for model, by in table(d).items():
        for s, r in by.items():
            print(f"{model:24} {s:16} {r}")
