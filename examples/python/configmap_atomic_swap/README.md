# configmap_atomic_swap

**Author: Sandeep Belgavi**

Companion to the guide *Kubernetes ConfigMap Updates Reach Pods Late or Never: Volumes, subPath, Environment Variables and Watching the Right File* on aicassindra.com
(https://aicassindra.com/blogs/distributed/kubernetes_configmap_update_propagation.html).

`atomic_volume.py` models, in memory, the layout the kubelet's `AtomicWriter` uses for ConfigMap volumes: visible files resolve through a `..data` pointer to a hidden timestamped directory. An update writes a complete new directory, swaps the pointer in one step and removes the old directory. No cluster and no real symlinks are needed.

Two reloaders watch a help-desk configuration for Belgavi's Book Store made of two files that must agree, `refund.yaml` (`max_refund`) and `limits.yaml` (`approval_cap`):

- `FileIdentityReloader` keeps the file object it opened first, like a process holding an inode or a watch on the file itself.
- `DataPointerReloader` watches `..data`, reads every file of the new version, validates them together, and swaps one snapshot only if validation passes. It counts failures and records a content hash per version.

Files: atomic_volume.py, test_atomic_volume.py, expected_output.json.

## Prerequisites

Python 3.11 or newer; tested with CPython 3.13 on Windows. Standard library only.

## Run

```
python atomic_volume.py
python -m unittest -v
```

## Expected results

| Version | Files | Identity reloader sees | Pointer reloader runs with | Failures |
| --- | --- | --- | --- | --- |
| v2 | max_refund 1800, cap 2000 | 1500 | 1800 | 0 |
| v3 | max_refund 2500, cap 2000 (disagree) | 1500 | 1800 (v3 rejected) | 1 |
| v4 | max_refund 2500, cap 3000 | 1500 | 2500 | 1 |

The identity reloader never leaves version 1. The pointer reloader sees all three changes, rejects the inconsistent one and keeps running on the last valid snapshot.

## Tests

Six tests: the recorded output, the identity reloader stuck on v1, every version seen through the pointer, rejection with the old snapshot kept, readers never seeing a mix of versions, and old directories removed.

## Limitations

- The model has no timing: it does not show the kubelet sync period or cache delay before a pod sees an update.
- A real watch uses inotify or fanotify on the mount directory; here the reloader polls the pointer.
- `subPath` mounts and environment variables, which never update, are described in the guide but not modelled.
