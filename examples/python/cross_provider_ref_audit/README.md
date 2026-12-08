# cross_provider_ref_audit

**Author: Sandeep Belgavi**

Companion to the guide *Traefik 3.8.1: An Empty crossProviderNamespaces List Now Denies Instead of Allowing All*
on aicassindra.com (https://aicassindra.com/blogs/security/traefik_3_8_1_empty_cross_provider_namespaces.html).

Traefik pull request 14384 (merged 2026-11-27, released 2026-12-07 in v3.8.1, v3.7.21 and v2.11.65) makes an
explicitly empty `crossProviderNamespaces` list reject every Kubernetes resource that declares a cross-provider
reference such as `security-headers@file` or `api@internal`. Before the fix the empty list was decoded as unset and
allowed everything. This audit lists the references that change behaviour on upgrade.

- `audit.py`: `allowed`, `audit` and `upgrade_breaks`, plus a runner over `resources.json`.
- `resources.json`: four synthetic Belgavi's Book Store IngressRoutes and three option values (`[]`, unset,
  `["traefik"]`). `expected_output.json` is the runner's output.
- `test_audit.py`: the semantics table and the worked example from the guide.

## Prerequisites

Python 3.11 or newer, standard library only. Tested with Python 3.13. No Traefik instance or cluster is contacted.

## Run

```
python audit.py
python -m unittest -v
```

With `[]`, the `catalog`, `cases` and `dashboard` routes break on upgrade. With unset or `["traefik"]` nothing
changes on upgrade; `["traefik"]` rejects the two team routes both before and after.

## Building the export

Each resource needs `namespace`, `kind`, `name` and `refs`: every service and middleware name it references,
including middleware names in the `traefik.ingress.kubernetes.io/router.middlewares` annotation of Ingress objects.
A starting point is `kubectl get ingressroutes,ingressroutetcps,ingressrouteudps,traefikservices,middlewares,ingresses -A -o json`
followed by a small extraction script for your resource shapes.

## Limitations

- The audit only sees references in the export it is given. Gateway API `backendRefs` and filters need checking by hand.
- Per the field description in the v3.8.1 source, the CRD option governs IngressRoute, IngressRouteTCP,
  IngressRouteUDP and TraefikService; the audit flags any listed resource with an `@` reference.
- Not run against a Traefik instance in this repository.
