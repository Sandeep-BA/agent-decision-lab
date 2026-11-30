# kubectl apply Keeps Resetting the Replicas an Autoscaler Set: Field Managers, Server-Side Apply and Conflicts

Author: **Sandeep Belgavi**.

Original teaching example, companion to *kubectl apply Keeps Resetting the Replicas an Autoscaler Set: Field Managers, Server-Side Apply and Conflicts* (https://aicassindra.com/blogs/distributed/kubernetes_server_side_apply_replicas_hpa.html).

`ownership.py` models Kubernetes field ownership for scalar fields: server-side apply with conflicts, shared ownership and release, non-apply updates that take ownership, and client-side apply with a last-applied annotation. `example.py` replays a Deployment whose manifest sets `spec.replicas` while an autoscaler scales it, and `lint_replicas()` is a CI check.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install. No cluster is contacted.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: client-side apply puts replicas back to 3 on every run; server-side apply raises a conflict and leaves 7; `--force-conflicts` sets 3 and takes ownership; removing replicas before anyone else owns the field resets it to the default of 1; the documented handover (a temporary manager applies the same value, then the manifest drops the field) keeps 3 until the autoscaler writes and owns it; the lint flags the Deployment that sets replicas.

## Limitations

A teaching model of the documented rules for scalar fields only; it does not model lists, maps, subresources or API versions. Field manager names on a real cluster are in metadata.managedFields. All data is synthetic. Views are my own and do not represent any employer, past or present.
