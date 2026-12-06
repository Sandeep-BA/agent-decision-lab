"""Reversible encoding and JSON-lines logging for untrusted values. Author: Sandeep Belgavi."""
import json, logging, unicodedata


def log_safe(value, limit=200):
    out = []
    for ch in value[:limit]:
        cat = unicodedata.category(ch)
        if ch == "\\":
            out.append("\\\\")
        elif cat in ("Cc", "Zl", "Zp"):
            out.append("\\u%04x" % ord(ch))
        else:
            out.append(ch)
    if len(value) > limit:
        out.append("...")
    return "".join(out)


class JsonFormatter(logging.Formatter):
    def format(self, record):
        doc = {"ts": self.formatTime(record), "level": record.levelname, "event": record.getMessage()}
        doc.update(getattr(record, "fields", {}))
        return json.dumps(doc, ensure_ascii=True)
