# etcd_range_end_rbac

**Author: Sandeep Belgavi**

Companion to the guide *etcd 3.6.18 and 3.5.37: An Empty range_end Read Every Key as a Single-Key User* on aicassindra.com
(https://aicassindra.com/blogs/distributed/etcd_empty_range_end_rbac_fix.html) and to the lab
*etcd range_end and RBAC: what an empty end key can read* (https://aicassindra.com/labs/distributed/etcd_range_end_rbac.html).

Two parts:

- `range_model.py` is an offline model of both sides of a Range request: how the auth check reads `range_end`
  (one key unless it has a length) and how the store reads it (before the fix, present but empty meant open-ended).
  It also models what reaches the server: client libraries never send an empty bytes field, raw gRPC keeps it on
  3.5 and 3.6, protobuf-go on 3.7 drops it, and an in-process Go caller keeps it everywhere.
- `probe_range_end.py` starts a throwaway single-member etcd from a directory of released binaries, creates keys
  `foo`, `goo`, `zoo`, a role with `read` on the single key `foo`, a user `reader`, enables auth, and sends
  hand-encoded `RangeRequest` messages over gRPC with `range_end` absent, present but empty, a zero byte and `fop`.

`recorded_results.json` is the probe output for 3.5.36, 3.6.17, 3.7.4, 3.5.37 and 3.6.18 (Windows binaries,
each checked against the release's `SHA256SUMS`, December 16, 2026).

Files: range_model.py, test_range_model.py, probe_range_end.py, recorded_results.json, requirements.txt, .env.example.

## Prerequisites

- Model and tests: Python 3.10 or newer, standard library only.
- Probe: `pip install -r requirements.txt` (grpcio 1.80.0) and etcd release binaries unpacked locally, for example
  from https://github.com/etcd-io/etcd/releases. Ports 23791 and 23801 must be free. Recorded with Python 3.13.5 on Windows 11.

## Run

```
python range_model.py
python -m unittest -v
python probe_range_end.py path/to/etcd-v3.6.17-windows-amd64 path/to/etcd-v3.6.18-windows-amd64
```

## Expected results

Keys returned to `reader` over raw gRPC (recorded and modelled):

| Version | absent | empty | zero byte | fop |
| --- | --- | --- | --- | --- |
| 3.5.36 | foo | foo, goo, zoo | denied | denied |
| 3.6.17 | foo | foo, goo, zoo | denied | denied |
| 3.7.4 | foo | foo | denied | denied |
| 3.5.37 | foo | foo | denied | denied |
| 3.6.18 | foo | foo | denied | denied |

`etcdctl get goo` as `reader` is denied on every version. The model adds that an in-process caller on 3.7.4 still
reads all three keys, which is why 3.7.5 carries the fix too.

## Tests

Four tests, all passing on Python 3.13.5: the model matches every recorded probe cell; the bypass appears only for
unfixed versions and the transports that deliver the empty field; after the fix, for every `range_end` form,
transport and four grants, the store never touches a key the auth check did not approve; an open-ended grant reads
everything from its key.

## Limitations

- The model covers Range and DeleteRange-style key selection for one grant and three keys. Txn, Compare, Watch and
  leases are not modelled, though the upstream fix covers Txn and Compare too.
- The probe was run on Windows binaries only, on loopback, with authentication over plain gRPC. It does not test TLS
  client certificates.
- The probe deletes its own data directory. Do not run it on a host where ports 23791 or 23801 are in use.
