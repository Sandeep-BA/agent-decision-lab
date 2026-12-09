# redis_exposure_check

**Author: Sandeep Belgavi**

Companion to the guide *Redis 8.12.2 and Valkey 9.2.2: Sentinel Hello Injection, a Shared Script Debugger and Revoked
Users in MULTI* on aicassindra.com (https://aicassindra.com/blogs/databases/redis_valkey_dec_2026_sentinel_script_debug.html).

An offline checker for the preconditions named in the December 2026 release notes and Valkey advisories. It reads text
you capture from a deployment and reports:

- the version and the first patched release for its line (Redis 8.2 to 8.12, Valkey 7.2 to 9.2);
- users other than administrators and the Sentinel user who may publish on `__sentinel__:hello`;
- users other than administrators who may run `SCRIPT DEBUG` (rules are evaluated in order, so `+@all -script|debug` is safe);
- whether the `default` user is on with `nopass`;
- for Sentinels, whether hostname mode is on and which `sentinel.conf` lines are not in your recorded baseline.

It never connects to a server and runs no exploit. `fixtures.json` holds three synthetic deployments of a Belgavi's Book
Store cache: before the upgrade, after the upgrade and ACL changes, and an older Redis line.

## Prerequisites

Python 3.11 or newer, standard library only. Tested with Python 3.13.

## Run

```
python exposure.py                 # uses fixtures.json
python exposure.py my-capture.json # your own capture, same shape as fixtures.json
python -m unittest -v
```

Capture the inputs with an administrative connection: `INFO server`, `ACL LIST`, and on each Sentinel
`SENTINEL CONFIG GET resolve-hostnames`, `SENTINEL CONFIG GET announce-hostnames` and the `sentinel.conf` file. Remove
password hashes before storing a capture; the checker does not need them.

Expected (`expected_output.json`): the first deployment needs an upgrade to 9.2.2, has `default` and `orders_app`
able to publish hello messages and run the debugger, an open `default` user and one injected
`client-reconfig-script` line; the second has no findings; the third runs a line with no patched release listed.

## Limitations

- ACL selectors in parentheses and key-permission details are ignored; channel patterns are matched simply.
- The version table covers the lines named in the release notes of December 8 and 9, 2026 only.
- A clean report means the published preconditions do not hold; it is not a security audit.
