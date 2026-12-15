"""Order of the kubelet's local ephemeral storage limit checks, on synthetic pods. Author: Sandeep Belgavi.

Follows localStorageEviction in pkg/kubelet/eviction/eviction_manager.go (Kubernetes v1.37.4):
1. each emptyDir against its sizeLimit (memory-backed volumes skipped here),
2. the pod's total usage against the sum of its containers' ephemeral-storage limits,
3. each container's logs, plus its writable layer unless the node has a dedicated image filesystem,
   against its own limit.
The first check that fires evicts the pod with a 1 second grace period. Messages follow the kubelet's
format strings. This file reads no cluster and measures no disk; usage numbers are inputs.
"""
from __future__ import annotations

import json

Mi = 1024 * 1024
Gi = 1024 * Mi
GRACE_SECONDS = 1


def quantity(n: int) -> str:
    return f"{n // Gi}Gi" if n % Gi == 0 else f"{n // Mi}Mi"


def first_eviction(pod: dict, dedicated_imagefs: bool = False) -> dict:
    for v in pod["volumes"]:
        if v.get("medium") == "Memory":
            continue
        if v.get("size_limit") and v["used"] > v["size_limit"]:
            return {"check": "emptyDir", "grace_seconds": GRACE_SECONDS,
                    "message": f'Usage of EmptyDir volume "{v["name"]}" exceeds the limit "{quantity(v["size_limit"])}". '}
    limits = [c["limit"] for c in pod["containers"] if c.get("limit")]
    if limits:
        total_limit = sum(limits)
        used = sum(v["used"] for v in pod["volumes"] if v.get("medium") != "Memory")
        used += sum(c["rootfs"] + c["logs"] for c in pod["containers"]) + pod.get("etc_hosts", 0)
        if used > total_limit:
            return {"check": "pod_total", "grace_seconds": GRACE_SECONDS, "used": used, "limit": total_limit,
                    "message": f"Pod ephemeral local storage usage exceeds the total limit of containers {quantity(total_limit)}. "}
    for c in pod["containers"]:
        used = c["logs"] + (0 if dedicated_imagefs else c["rootfs"])
        if c.get("limit") and used > c["limit"]:
            return {"check": "container", "grace_seconds": GRACE_SECONDS,
                    "message": f'Container {c["name"]} exceeded its local ephemeral storage limit "{quantity(c["limit"])}". '}
    return {"check": None, "message": "no eviction"}


def export_pod(scratch: int, exporter_rootfs: int, exporter_logs: int, sidecar_logs: int, scratch_visible: int | None = None) -> dict:
    """The nightly export pod: scratch emptyDir 1Gi, exporter limit 2Gi, sidecar limit 256Mi."""
    return {"volumes": [{"name": "scratch", "size_limit": 1 * Gi, "used": scratch if scratch_visible is None else scratch_visible}],
            "containers": [{"name": "exporter", "limit": 2 * Gi, "rootfs": exporter_rootfs, "logs": exporter_logs},
                           {"name": "sidecar", "limit": 256 * Mi, "rootfs": 10 * Mi, "logs": sidecar_logs}]}


SNAPSHOTS = {
    "scratch_over_size_limit": export_pod(1229 * Mi, 300 * Mi, 100 * Mi, 20 * Mi),
    "pod_total_over_no_container_over": export_pod(900 * Mi, 1100 * Mi, 200 * Mi, 200 * Mi),
    "sidecar_logs_over": export_pod(100 * Mi, 300 * Mi, 50 * Mi, 300 * Mi),
    "deleted_open_file_hidden_from_scan": export_pod(1536 * Mi, 300 * Mi, 50 * Mi, 20 * Mi, scratch_visible=0),
}


def main() -> None:
    out = {name: first_eviction(pod) for name, pod in SNAPSHOTS.items()}
    out["writable_layer_on_dedicated_imagefs"] = first_eviction(export_pod(0, 2100 * Mi, 50 * Mi, 20 * Mi), dedicated_imagefs=True)
    out["writable_layer_on_single_filesystem"] = first_eviction(export_pod(0, 2100 * Mi, 50 * Mi, 20 * Mi))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
