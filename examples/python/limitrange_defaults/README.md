# limitrange_defaults

**Author: Sandeep Belgavi**

Companion to the guide *Kubernetes LimitRange Defaults: Where a Pod Gets Values You Never Wrote* on aicassindra.com
(https://aicassindra.com/blogs/distributed/kubernetes_limitrange_default_injection.html).

`limitrange_model.py` models, for one container and CPU only, the steps that decide a Pod's final request and limit,
as read from the Kubernetes v1.37.4 source and the LimitRange concept page:

1. `SetDefaults_LimitRangeItem` (pkg/apis/core/v1/defaults.go): a missing default limit becomes `max`; a missing
   `defaultRequest` becomes the default limit, and only then `min`.
2. `SetDefaults_Pod`: a container with a limit but no request gets the request copied from the limit.
3. LimitRanger mutating admission (plugin/pkg/admission/limitranger/admission.go): each missing request and limit is
   filled independently and recorded in the `kubernetes.io/limit-ranger` annotation.
4. Pod object validation: request greater than limit is rejected as Invalid.
5. LimitRanger validating admission: `min`, `max` and `maxLimitRequestRatio`, rejected with 403 Forbidden.

**It was not run against a cluster.** Confirm on your own cluster with `kubectl apply --dry-run=server -f pod.yaml -o yaml`.

Files: limitrange_model.py, test_limitrange_model.py, recorded_output.txt, expected_output.json, requirements.txt,
.env.example.

## Prerequisites

Python 3.10 or newer, standard library only. Recorded with Python 3.13.5 on Windows 11. No cluster, kubeconfig or
credentials are used; `.env.example` is empty on purpose.

## Run

```
python limitrange_model.py
python limitrange_model.py --json
python -m unittest -v
```

## Expected results

With the documentation's example LimitRange (default 500m, defaultRequest 500m, max 1, min 100m), from
`recorded_output.txt`:

| Container sets | Final request | Final limit | Result |
| --- | --- | --- | --- |
| nothing | 500m | 500m | admitted, both filled |
| limit 800m | 800m | 800m | admitted, request copied from limit |
| request 300m | 300m | 500m | admitted, limit filled |
| request 700m | 700m | 500m | rejected: must be less than or equal to cpu limit |
| request and limit 700m | 700m | 700m | admitted |
| limit 2 | 2 | 2 | rejected: maximum cpu usage per Container is 1, but limit is 2 |
| request 50m, limit 500m | 50m | 500m | rejected: minimum cpu usage per Container is 100m, but request is 50m |

A LimitRange with defaultRequest 250m, default 1, min 100m and max 2 admits request-only containers from 100m to
1 CPU when `maxLimitRequestRatio` is 10, but rejects 100m and 200m when it is 4 (ratios 10 and 5). 1200m is rejected
in both cases because it exceeds the filled 1 CPU limit.

## Tests

Twelve tests, all passing on Python 3.13.5: the LimitRange item defaulting order, the documented conflict, Pod
defaulting before admission, the annotation text, the order of object validation and LimitRange validation, the
max and min messages, the ratio cases, no LimitRange, and equality with `expected_output.json`.

## Limitations

- One container and CPU only. Memory, ephemeral storage, init containers, Pod-level and PVC limits are not modelled.
- One LimitRange. With several in a namespace the documentation says the default applied is not deterministic.
- Error strings follow the source but are abbreviated; the API server adds field paths and object names.
- Admission webhooks, ResourceQuota and in-place resize are outside the model.
