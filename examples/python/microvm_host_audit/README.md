# A Firecracker Guest Escape Ran Without the Jailer: Patch the Host Kernel and Treat the Jailer as the Boundary

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Firecracker Guest Escape Ran Without the Jailer: Patch the Host Kernel and Treat the Jailer as the Boundary* (https://aicassindra.com/blogs/security/firecracker_guest_escape_jailer_boundary.html).

`example.py` reads a host inventory JSON (kernel fix evidence, each Firecracker process's parent, uid, arguments, chroot, network namespace and cgroup limits, host process environment variable names, readable files) and reports findings by severity. `fixtures/` holds two synthetic hosts: one that mirrors the published test setup (no jailer, root, no fix evidence) and one jailed host.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
python example.py my-host-inventory.json   # audit your own inventory
```

## Expected output

`expected.json`: the lab-style host has nine findings, three critical (no fix evidence, no jailer, root); the jailed host has one, the fix evidence.

## Limitations

Reads only the inventory you supply; it does not inspect a live system, test for the vulnerability or exploit anything. A version string is never treated as fix evidence. All data is synthetic. Views are my own and do not represent any employer, past or present.
