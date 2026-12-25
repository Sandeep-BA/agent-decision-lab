# k8s_image_pull_policy

**Author: Sandeep Belgavi**

Companion to the guide *Kubernetes imagePullPolicy and Mutable Tags: Which Node Runs Which Image* on aicassindra.com
(https://aicassindra.com/blogs/distributed/kubernetes_image_pull_policy_mutable_tags.html).

`pull_policy.py` reproduces the `imagePullPolicy` defaulting in Kubernetes v1.35.9 (`SetDefaults_Container` with `ParseImageName`) and models which image each node runs after a tag is re-pushed. The bookstore API's tag `2.4` first pointed at `sha256:aaaa`, then was pushed again as `sha256:bbbb`. With the defaulted `IfNotPresent`, two nodes that cached the first build keep running it and a new node pulls the second: two versions behind one tag. `Always` or a digest reference converge; `Never` fails on the empty node. It also shows the source-level case the docs page does not list: `:latest` together with a digest still defaults to `Always`.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: pull_policy.py, test_pull_policy.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only. No cluster is used.

## Run

```
python pull_policy.py
python -m unittest -v
```

## Expected output

See `expected_output.txt`: defaulted policy for seven references, then the image each node runs under four policies.

## Tests

Seven tests: the four documented defaulting rules, `:latest` plus digest, a registry port that is not a tag, explicit policy validation, the mixed rollout, convergence with Always or a digest, and Never on an empty node.

## Limitations

- A model, not a cluster run. Kubelet caching is keyed here by the reference string; real runtimes cache by digest and may reuse layers.
- The image reference parser is simplified (no docker.io normalisation, no validation).
- Admission controllers such as AlwaysPullImages, and KubeletEnsureSecretPulledImages credential checks, are not modelled.
