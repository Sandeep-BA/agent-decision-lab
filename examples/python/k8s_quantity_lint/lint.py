"""Lint container resources in Kubernetes manifests. Author: Sandeep Belgavi.

Reads JSON manifests, or YAML written in the simple block style used in most
manifests (see mini_yaml.py for what is supported). Dependency-free.
"""
import json, re
from decimal import Decimal
from pathlib import Path
from mini_yaml import load_all
from quantity import QuantityError, binary_hint, integer_value, parse_raw

BYTE_RESOURCES = ("memory", "ephemeral-storage")
MIB = 2 ** 20
XMX = re.compile(r"-Xmx(\d+)([kKmMgG]?)")
JAVA_UNITS = {"": 1, "k": 2 ** 10, "m": 2 ** 20, "g": 2 ** 30}


def containers(doc):
    spec = doc.get("spec", {})
    pod = spec.get("template", {}).get("spec", spec) if isinstance(spec, dict) else {}
    for c in (pod.get("containers") or []) + (pod.get("initContainers") or []):
        yield c


def _xmx(container):
    words = [str(w) for w in (container.get("command") or []) + (container.get("args") or [])]
    words += [str(e.get("value", "")) for e in container.get("env") or [] if e.get("name") in ("JAVA_TOOL_OPTIONS", "JAVA_OPTS")]
    for w in words:
        m = XMX.search(w)
        if m:
            return int(m.group(1)) * JAVA_UNITS[m.group(2).lower()]
    return None


def lint_container(where, c):
    out = []
    res = c.get("resources") or {}
    parsed = {}
    for kind in ("requests", "limits"):
        for name, text in (res.get(kind) or {}).items():
            at = f"{where} {kind}.{name}={text}"
            try:
                raw, value, family, suffix = parse_raw(text)
            except QuantityError as e:
                out.append(("error", "unknown-suffix", at, str(e)))
                continue
            parsed[(kind, name)] = value
            if name in BYTE_RESOURCES:
                if value != value.to_integral_value():
                    out.append(("error", "fractional-bytes", at, f"{value} bytes; the server warns and rounds up to {integer_value(text)}"))
                if name == "memory" and value < MIB:
                    out.append(("error", "implausibly-small-memory", at, f"{value} bytes is under 1Mi; suffix mistake?"))
                if family == "decimal" and suffix in ("k", "M", "G", "T", "P", "E"):
                    out.append(("warning", "decimal-suffix", at, f"{int(value)} bytes = {binary_hint(int(value))}; use the binary suffix if that was meant"))
            if name == "cpu" and Decimal(0) < raw < Decimal("0.001"):
                out.append(("warning", "sub-millicore-cpu", at, "rounded up to 1m"))
    for name in {n for _, n in parsed}:
        req, lim = parsed.get(("requests", name)), parsed.get(("limits", name))
        if req is not None and lim is not None and req > lim:
            out.append(("error", "request-above-limit", f"{where} {name}", f"request {req} > limit {lim}"))
    heap, lim = _xmx(c), parsed.get(("limits", "memory"))
    if heap is not None and lim is not None and lim >= MIB and heap >= lim:
        out.append(("warning", "heap-at-or-above-limit", f"{where} -Xmx", f"heap {binary_hint(heap)} >= memory limit {binary_hint(int(lim))} before non-heap memory"))
    return out


def lint_text(text, source):
    docs = [json.loads(text)] if text.lstrip().startswith("{") else load_all(text)
    findings = []
    for doc in docs:
        name = f"{source}:{doc.get('kind', '?')}/{doc.get('metadata', {}).get('name', '?')}"
        for c in containers(doc):
            findings += lint_container(f"{name} container {c.get('name', '?')}", c)
    return findings


def lint_paths(paths):
    out = []
    for p in sorted(paths):
        out += lint_text(Path(p).read_text(encoding="utf-8"), Path(p).name)
    return out
