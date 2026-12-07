# Kubernetes Quantities: 128m of Memory Is a Fraction of a Byte, and Other Suffix Traps

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/distributed/kubernetes_quantity_suffixes_millibytes.html

A dependency-free lint for container resources in Kubernetes manifests. It parses quantities with apimachinery's suffix table and reports fractional bytes, implausibly small memory, decimal suffixes on memory, unknown suffixes, requests above limits, sub-millicore CPU and a JVM heap at or above the memory limit.

## Prerequisites

Python 3.11 or later. Standard library only; `requirements.txt` is empty on purpose.

## Commands

```text
python demo.py
python demo.py path/to/manifest.yaml ...
python -m unittest discover -v
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

All data is synthetic (Belgavi's Book Store help-desk cases and services). On the three synthetic manifests: `128m` memory in the catalogue service (fractional bytes, under 1Mi), `1G` beside `-Xmx1g` in search, a `0.0005` CPU request in the warm-up pod, and `250K` ephemeral storage plus a CPU request above its limit in checkout. Exit status 1 when any error is found. `recorded-output.json` is the output of `python demo.py` on December 7, 2026.

## Limitations

The YAML reader supports only simple block-style manifests (no anchors, multi-line strings or flow mappings); feed JSON or use a real parser otherwise. The parser is independent of apimachinery; confirm with `kubectl apply --dry-run=server --warnings-as-errors`.

Views are my own and do not represent any employer, past or present.
