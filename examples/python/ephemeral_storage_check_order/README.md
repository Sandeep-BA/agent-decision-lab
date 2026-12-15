# ephemeral_storage_check_order

**Author: Sandeep Belgavi**

Companion to the guide *Kubernetes Ephemeral Storage Evictions: Three Checks, One Second and the Pod Total* on aicassindra.com
(https://aicassindra.com/blogs/distributed/kubernetes_ephemeral_storage_eviction.html).

`eviction_checks.py` reimplements the order of the kubelet's local storage limit checks from `localStorageEviction` in `pkg/kubelet/eviction/eviction_manager.go` at Kubernetes v1.37.4, and applies it to usage snapshots of a synthetic nightly export pod:

1. each `emptyDir` against its `sizeLimit`;
2. the pod's total usage (volumes, writable layers, logs) against the sum of its containers' `ephemeral-storage` limits;
3. each container's logs, plus its writable layer unless the node has a dedicated image filesystem, against its own limit.

The first check that fires evicts the pod with `immediateEvictionGracePeriodSeconds`, which is 1. Messages use the kubelet's format strings, including their trailing space.

The pod: `scratch` emptyDir with a 1Gi `sizeLimit`, `exporter` container limited to 2Gi, `sidecar` limited to 256Mi.

Files: eviction_checks.py, test_eviction_checks.py, expected_output.json, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13.5 on Windows 11. Standard library only. No cluster is contacted.

## Run

```
python eviction_checks.py
python -m unittest -v
```

## Expected results

| Snapshot | First check that fires |
| --- | --- |
| `scratch` at 1229Mi | emptyDir: `Usage of EmptyDir volume "scratch" exceeds the limit "1Gi".` |
| scratch 900Mi, exporter layer 1100Mi + logs 200Mi, sidecar logs 200Mi | pod total, 2410Mi over `2304Mi` |
| sidecar logs 300Mi | container: `Container sidecar exceeded its local ephemeral storage limit "256Mi".` |
| 1.5Gi file deleted while still open (invisible to a periodic scan) | no eviction |
| exporter writable layer 2100Mi, dedicated image filesystem | no eviction |
| same on a single filesystem | container: `Container exporter exceeded its local ephemeral storage limit "2Gi".` |

## Tests

Six tests: the recorded output, the emptyDir check winning when two checks would fire, the summed pod limit, memory-backed volumes not counting as disk, no pod check without limits, and the one-second grace period.

## Limitations

- The order and arithmetic only. Usage numbers are inputs; the kubelet gets them from its stats provider, by periodic scanning or, with the `LocalStorageCapacityIsolationFSQuotaMonitoring` feature gate, project quotas.
- The deleted-open-file row models the scan's blind spot by setting the visible usage to zero.
- Node-pressure eviction, taints, init containers and the `InPlacePodVerticalScalingMemoryBackedVolumes` gate are not modelled. Memory-backed volumes are always skipped here.
- How the pod total treats writable layers on a dedicated image filesystem is not modelled separately; the pod total always includes them.
