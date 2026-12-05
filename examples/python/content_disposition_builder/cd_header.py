"""Build a Content-Disposition header from a stored display name. Author: Sandeep Belgavi."""
import re
import unicodedata
import urllib.parse

WINDOWS_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}


def safe_name(name, max_len=120):
    name = unicodedata.normalize("NFC", name)
    if any(unicodedata.category(c) in ("Cc", "Cf") for c in name):
        raise ValueError("control or format character in filename")
    name = re.sub(r'[\\/:*?"<>|]', "_", name).strip(" .")
    stem, dot, ext = name.rpartition(".")
    if not dot:
        stem, ext = name, ""
    if stem.split(".")[0].upper() in WINDOWS_RESERVED:
        stem = "_" + stem
    stem = stem.replace(".", "_")  # one extension only
    return (stem[: max_len - len(ext) - 1] or "download") + (dot + ext if ext else "")


def content_disposition(display_name, disposition="attachment"):
    if disposition not in ("attachment", "inline"):
        raise ValueError("disposition must be attachment or inline")
    name = safe_name(display_name)
    ascii_name = name.encode("ascii", "replace").decode().replace("?", "_")
    star = urllib.parse.quote(name, safe="")
    return f"{disposition}; filename=\"{ascii_name}\"; filename*=UTF-8''{star}"
