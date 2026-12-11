"""Owner-reference names as URL path segments: what a lookup URL becomes, the client-go rule that now
rejects unsafe names, the admission-policy condition from the advisory, and an audit-log filter.
Author: Sandeep Belgavi. Synthetic objects and audit events; no cluster is contacted."""
from __future__ import annotations
import json, posixpath, sys
from urllib.parse import urlsplit

def is_path_segment_name(name: str) -> list[str]:
    """Same rule as apimachinery content.IsPathSegmentName: not '.' or '..', no '/' or '%'.
    Like the original, it does not reject the empty string."""
    if name in (".", ".."):
        return [f"may not be '{name}'"]
    return [f"may not contain '{c}'" for c in ("/", "%") if c in name]

def lookup_path(namespace: str, resource: str, name: str) -> str:
    """The path a naive client builds by string concatenation, before any server-side cleaning."""
    return f"/api/v1/namespaces/{namespace}/{resource}/{name}"

def effective_path(path: str) -> str:
    """What the path means after dot-segment removal (RFC 3986 section 5.2.4), as most routers see it."""
    cleaned = posixpath.normpath(path)
    return cleaned + ("/" if path.endswith("/") and cleaned != "/" else "")

def classify(path: str) -> str:
    parts = effective_path(path).strip("/").split("/")
    # api, v1, namespaces, {ns}, {resource}, {name}, {subresource}...
    if len(parts) >= 7 and parts[5]:
        return f"{parts[6]} subresource of {parts[4]}/{parts[5]}"
    if len(parts) == 6 and parts[5]:
        return f"{parts[4]} object {parts[5]}"
    if len(parts) == 5 or (len(parts) == 6 and not parts[5]):
        return f"collection of {parts[4]}"
    if len(parts) == 4:
        return f"namespace {parts[3]} itself"
    return "other"

def admission_allows(owner_names: list[str]) -> bool:
    """Python form of the advisory's ValidatingAdmissionPolicy expression."""
    return all("/" not in n and "%" not in n and n not in (".", "..") for n in owner_names)

def gc_proxy_requests(audit_events: list[dict]) -> list[dict]:
    """Python form of the advisory's jq filter over JSON-lines audit events."""
    gc = "system:serviceaccount:kube-system:generic-garbage-collector"
    return [{"ts": e["requestReceivedTimestamp"], "resource": e["objectRef"].get("resource"),
             "ns": e["objectRef"].get("namespace"), "name": e["objectRef"].get("name")}
            for e in audit_events
            if e["user"]["username"] == gc and e["objectRef"].get("subresource") == "proxy"]

NAMES = [("configmaps", "catalog-sync"), ("replicasets", "orders-7f9c"), ("configmaps", "."), ("configmaps", ".."),
         ("pods", "web-0/proxy/"), ("configmaps", "..%2Fsecrets"), ("services", "a%2Fb"), ("configmaps", "")]
AUDIT = [
    {"requestReceivedTimestamp": "2026-12-11T05:01:02Z", "user": {"username": "system:serviceaccount:kube-system:generic-garbage-collector"},
     "objectRef": {"resource": "configmaps", "namespace": "bookstore", "name": "catalog-sync"}},
    {"requestReceivedTimestamp": "2026-12-11T05:01:09Z", "user": {"username": "system:serviceaccount:kube-system:generic-garbage-collector"},
     "objectRef": {"resource": "pods", "namespace": "bookstore", "name": "web-0", "subresource": "proxy"}},
    {"requestReceivedTimestamp": "2026-12-11T05:02:00Z", "user": {"username": "tanishka"},
     "objectRef": {"resource": "pods", "namespace": "bookstore", "name": "web-0", "subresource": "proxy"}},
]

def report():
    rows = []
    for resource, n in NAMES:
        p = lookup_path("bookstore", resource, n)
        rows.append({"resource": resource, "name": n, "client_go_errors": is_path_segment_name(n), "admission_allows": admission_allows([n]),
                     "built_path": p, "effective_path": effective_path(p), "targets": classify(p)})
    return {"names": rows, "gc_proxy_requests": gc_proxy_requests(AUDIT)}

if __name__ == "__main__":
    json.dump(report(), sys.stdout, indent=1); print()
