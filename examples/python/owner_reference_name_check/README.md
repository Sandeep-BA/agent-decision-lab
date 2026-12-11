# owner_reference_name_check

**Author: Sandeep Belgavi**

Companion to the guide *Kubernetes 1.37.4 and CVE-2026-126533: Object Names Must Be Path Segments Before They Become URLs* on aicassindra.com
(https://aicassindra.com/blogs/distributed/kubernetes_1_37_4_owner_reference_name_gc_token.html).

`ownerref.py` shows how an owner reference name is placed into a request path, what the path becomes after normalisation and which object it would reach, with a check modelled on the path-segment rule in client-go (reject ".", "..", and names containing "/" or "%").

Files: ownerref.py, test_ownerref.py, expected_output.json.

## Prerequisites

Python 3.11 or newer; tested with Python 3.13 on Windows. Standard library only. No cluster is needed.

## Run

```
python ownerref.py
python -m unittest -v
```

## Expected results

Valid names such as catalog-sync and orders-7f9c build the expected path. The name ".." climbs to the namespace path and "web-0/proxy/" reaches a pod proxy subresource; the client-go rule rejects both, as well as "." and names with "%". The empty name is not checked by that rule.

## Tests

The tests check the recorded output, the rule against the apimachinery one, the proxy and namespace cases, that admission and the client rule agree on non-empty names, and an audit filter.

## Limitations

- This is a model of the path rule, not the Kubernetes source.
- The fix is the upgrade to 1.37.4, 1.36.8 or 1.35.12; the example does not patch a cluster.
