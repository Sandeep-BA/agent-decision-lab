"""Forge a record, then show the defences. Author: Sandeep Belgavi."""
import io, json, logging
from safelog import JsonFormatter, log_safe

FORGED = "Jenya\n2026-12-06 10:00:00 INFO refund approved case=CASE-7781 amount=4999 by=Geetha"
SEPARATORS = {"lf": "\n", "cr": "\r", "nel": "\u0085", "ls": "\u2028"}


def capture(formatter, msg, *args, **extra):
    buf = io.StringIO(); h = logging.StreamHandler(buf); h.setFormatter(formatter)
    log = logging.getLogger("demo.%d" % id(buf)); log.handlers[:] = [h]; log.propagate = False; log.setLevel(logging.INFO)
    log.info(msg, *args, **extra)
    return buf.getvalue()


plain = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
RESULT = {"forged_lines": capture(plain, "return note added customer=%s", FORGED).splitlines()[1:],
          "readers": {}}
for name, sep in SEPARATORS.items():
    value = "Tanishka" + sep + "INFO forged"
    raw = capture(logging.Formatter("%(levelname)s %(message)s"), "customer=%s", value)
    safe = capture(logging.Formatter("%(levelname)s %(message)s"), "customer=%s", log_safe(value))
    js = capture(JsonFormatter(), "return_note_added", extra={"fields": {"customer": value}})
    RESULT["readers"][name] = {"raw": [len(raw.rstrip("\n").split("\n")), len(raw.splitlines())],
                               "encoded": [len(safe.rstrip("\n").split("\n")), len(safe.splitlines())],
                               "json": [len(js.rstrip("\n").split("\n")), len(js.splitlines())]}

if __name__ == "__main__":
    print(json.dumps(RESULT, indent=2))
