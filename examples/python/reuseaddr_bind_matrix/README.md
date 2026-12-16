# reuseaddr_bind_matrix

**Author: Sandeep Belgavi**

Companion to the guide *SO_REUSEADDR Means Different Things on Windows and Linux: A Measured Bind Matrix* on
aicassindra.com (https://aicassindra.com/blogs/networking/so_reuseaddr_windows_vs_linux.html).

- `bind_probe.py` starts a first process that binds and listens on a TCP port, then a second process that tries to
  bind the same port, for every combination of option (none, `SO_REUSEADDR`, `SO_EXCLUSIVEADDRUSE`) and address
  (`0.0.0.0`, `127.0.0.1`): 36 combinations, both processes as the current user.
- `receiver_probe.py` lets a second "intruder" process bind the service's port and records which process accepts a
  connection to 127.0.0.1.
- `http_server_twice.py` binds two `http.server.HTTPServer` instances (which set `allow_reuse_address = 1`) to the
  same wildcard port.
- `listener.py` is the helper from the guide: `SO_EXCLUSIVEADDRUSE` on Windows, `SO_REUSEADDR` elsewhere.

Files: bind_probe.py, receiver_probe.py, http_server_twice.py, listener.py, test_bind_behaviour.py,
recorded_windows.txt, recorded_windows.json, recorded_receiver.txt, recorded_http_server_twice.txt,
requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only. `SO_EXCLUSIVEADDRUSE` exists only on Windows; on other systems the
probes report the exclusive rows as errors. Recorded on Windows 11 build 26300 with Python 3.13.5, as one user. No
traffic leaves the machine. Wildcard binds reserve a port on all interfaces for a moment, so a desktop firewall may
ask once. No credentials are used; `.env.example` is empty on purpose.

## Run

```
python bind_probe.py --json matrix.json
python receiver_probe.py
python http_server_twice.py
python -m unittest -v
```

## Expected results on Windows 11 (same user)

All 36 rows of `recorded_windows.txt` match Microsoft's documented same-user table. A selection:

| First socket | Second socket | Second bind |
| --- | --- | --- |
| default, 0.0.0.0 | default, 127.0.0.1 | Success |
| default, 0.0.0.0 | SO_REUSEADDR, 0.0.0.0 | ACCESS (10013) |
| default, 0.0.0.0 | SO_REUSEADDR, 127.0.0.1 | Success |
| SO_REUSEADDR, 0.0.0.0 | SO_REUSEADDR, 0.0.0.0 | Success |
| SO_EXCLUSIVEADDRUSE, 0.0.0.0 | anything | INUSE or ACCESS |
| SO_EXCLUSIVEADDRUSE, 127.0.0.1 | default, 0.0.0.0 | Success |

`recorded_receiver.txt`:

```
service on 0.0.0.0, intruder 127.0.0.1 with no option: second bind ok; ... accepted by intruder
service on 0.0.0.0, intruder 127.0.0.1 with SO_REUSEADDR: second bind ok; ... accepted by intruder
service on 0.0.0.0 with SO_EXCLUSIVEADDRUSE, intruder 127.0.0.1 with SO_REUSEADDR: second bind bind-failed 10013; ... accepted by service
service on 127.0.0.1, intruder 0.0.0.0 with no option: second bind ok; ... accepted by service
```

`recorded_http_server_twice.txt`: `two HTTPServer on 0.0.0.0, same port: second bind ok`.

## Tests

Five tests, all passing on Python 3.13.5 on Windows: the recording has 36 rows, matches the documented cells, and
shows an exclusive wildcard socket blocking every second bind; the listener rebinds after close; and on Windows an
`SO_REUSEADDR` intruder cannot bind next to the exclusive listener. The Windows-only test is skipped elsewhere.

## Limitations

- Measured on one Windows build as one user. Microsoft documents stricter results when the two sockets belong to
  different user accounts.
- No Linux machine was used for this recording. The guide's Linux statements come from the `socket(7)` man page;
  run the probes on Linux to see its matrix.
- IPv4 only. Dual-stack IPv6 sockets reserve the port on both stacks, which changes some rows.
- TCP only; UDP and multicast have their own sharing rules.
