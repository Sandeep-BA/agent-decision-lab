"""Score the same verdict lines with ADK Python's DefaultAutoRaterResponseParser. Author: Sandeep Belgavi.

Builds one auto-rater response per verdict line and records the score ADK assigns. No model is called.
Run once per installed google-adk version.
"""
from importlib.metadata import version

from google.adk.evaluation.rubric_based_evaluator import DefaultAutoRaterResponseParser

from verdicts import CORPUS


def scores():
    parser = DefaultAutoRaterResponseParser()
    out = []
    for verdict, _ in CORPUS:
        parsed = parser.parse(f"Property: Did the agent refund the book?\nRationale: see transcript.\nVerdict: {verdict}\n")
        out.append(parsed[0].score if parsed else "no item")
    return out


def main():
    got = scores()
    wrong = [(v, w, g) for (v, w), g in zip(CORPUS, got) if g != w]
    print(f"google-adk {version('google-adk')}: {len(wrong)} of {len(CORPUS)} differ from the careful reader")
    for v, w, g in wrong:
        print(f"   {v[:60]!r:<64} want {w}  got {g}")


if __name__ == "__main__":
    main()
