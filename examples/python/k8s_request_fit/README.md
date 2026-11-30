# A Pod Stays Pending on a Half-Empty Cluster: Requests, Allocatable and Fragmented Free Capacity

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Pod Stays Pending on a Half-Empty Cluster: Requests, Allocatable and Fragmented Free Capacity* (https://aicassindra.com/blogs/distributed/kubernetes_pending_pod_requests_fragmentation.html).

`example.py` computes node allocatable (capacity minus kubeReserved, systemReserved and the hard eviction threshold), free requestable CPU and memory per node, a FailedScheduling-style summary for a pending pod, a single consolidating move of a movable pod, and a request right-sized from usage samples. `fixtures.json` is a synthetic four-node cluster.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: allocatable 3,700m and 14,748 Mi per node; the 1,500m pod is Pending with 4,600m free in total but at most 1,400m on one node (`0/4 nodes are available: 4 Insufficient cpu.`); moving the recommender to node-a makes room on node-b; a 1,050m request fits three nodes.

## Limitations

Only the resource fit check: no affinity, taints, topology spread, ports, volumes or preemption. Real event wording varies by Kubernetes version. All data is synthetic. Views are my own and do not represent any employer, past or present.
