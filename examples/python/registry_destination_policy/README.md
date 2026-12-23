# registry_destination_policy

**Author: Sandeep Belgavi**

Companion to the guide *containerd 2.4.4 Checks Where Image Pulls Connect* on aicassindra.com
(https://aicassindra.com/blogs/distributed/containerd_2_4_4_destination_policy_ssrf.html).

`policy.py` is a teaching model of the destination policy that containerd 2.4.4 applies to the requests of an image pull: the IPv4 class table from callscreen v0.1.0, the class learned from the registry's first response, the scheme rules, proxies, report-only mode and image-supplied layer URLs. `scenarios()` replays the topologies from containerd's `docs/destination-policy.md` with synthetic hosts, so a pull plan can be reviewed before an upgrade.

Files: policy.py, test_policy.py, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13 on Windows 11.

## Run

```
python policy.py
python -m unittest -v
```

## Expected output

```
public registry, private blob store
    manifest https://registry.belgavi.example 34.120.10.5 public -> allowed (permitted)
    token realm https://auth.belgavi.example 34.120.10.9 public -> allowed (permitted)
    blob redirect https://blobs.belgavi.example 10.20.0.7 private -> denied (class private not permitted)
public registry, realm on the metadata address
    manifest https://registry.belgavi.example 34.120.10.5 public -> allowed (permitted)
    token realm http://169.254.169.254 169.254.169.254 metadata -> denied (scheme not permitted; class metadata not permitted)
private registry, other private and carrier NAT
    manifest https://registry.internal.example 10.0.0.5 private -> allowed (permitted)
    blob redirect https://store.internal.example 192.168.1.20 private -> allowed (permitted)
    blob redirect https://cache.internal.example 100.64.0.10 carrier-nat -> denied (class carrier-nat not permitted)
https registry, http realm
    manifest https://registry.belgavi.example 34.120.10.5 public -> allowed (permitted)
    token realm http://auth.belgavi.example 34.120.10.9 public -> denied (scheme not permitted)
local registry 127.0.0.1:5000
    manifest http://127.0.0.1 127.0.0.1 loopback -> allowed (permitted)
    blob http://127.0.0.1 127.0.0.1 loopback -> allowed (permitted)
registry through HTTPS_PROXY, NO_PROXY private blobs
    manifest https://registry.belgavi.example 34.120.10.5 public -> allowed (permitted)
    blob redirect (NO_PROXY) https://blobs.internal.example 10.20.0.7 private -> denied (class private not permitted)
first request fails before a response
    ping, TLS fails https://registry.internal.example 10.0.0.5 private -> allowed (permitted)
    token realm https://auth.internal.example 192.168.1.30 private -> denied (class private not permitted)
    manifest https://registry.internal.example 10.0.0.5 private -> allowed (permitted)
    token realm, again https://auth.internal.example 192.168.1.30 private -> allowed (permitted)
report-only mode
    manifest https://registry.belgavi.example 34.120.10.5 public -> allowed (permitted)
    blob redirect https://blobs.belgavi.example 10.20.0.7 private -> allowed (report-only) (class private not permitted)
layer URL https 151.101.1.1 -> fetched
layer URL http 151.101.1.1 -> denied, falls back to /blobs/ on the registry
layer URL https 10.1.2.3 -> denied, falls back to /blobs/ on the registry
```

## Tests

Five tests: the address classes, the eight documented topologies, localhost on port 443, proxied requests getting a scheme check only, and layer URLs.

## Limitations

- It is not containerd code and it was not run against containerd; it models the documented decisions.
- IPv4 only, one address per hostname; IPv6, NAT64 and DNS answers with several addresses are left out.
- Go programs that use the containerd client library are not screened unless they wire in callscreen themselves.
