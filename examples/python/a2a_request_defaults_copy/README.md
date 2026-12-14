# a2a_request_defaults_copy

**Author: Sandeep Belgavi**

Companion to the guide *a2a-python 1.4.1: send_message No Longer Writes Client Defaults Into Your Request* on aicassindra.com
(https://aicassindra.com/blogs/a2a/a2a_python_1_4_1_send_message_request_copy.html).

`reuse_probe.py` uses the published `a2a-sdk` package with a fake transport (`AsyncMock`) that records every request it is given; no network is used. Two `BaseClient` instances talk to a synthetic help-desk agent for Belgavi's Book Store:

- returns-desk: `polling=True`, accepts `text/plain`;
- order-status: `polling=False`, accepts `application/json`.

One `SendMessageRequest` with no configuration is sent through returns-desk, then order-status, then returns-desk again. For each call the probe records what the transport received and whether the caller's own request object was changed.

Files: reuse_probe.py, test_reuse_probe.py, recorded_1.4.0.json, recorded_1.4.1.json, requirements.txt, .env.example.

## Prerequisites

Python 3.11 or newer. Recorded with Python 3.13.5 and protobuf 7.37.0 in two virtual environments:

```
python -m venv a2a141 && a2a141/Scripts/python -m pip install -r requirements.txt
python -m venv a2a140 && a2a140/Scripts/python -m pip install a2a-sdk==1.4.0 protobuf==7.37.0
```

(On Linux and macOS the interpreter is `bin/python`.)

## Run

```
python reuse_probe.py
python -m unittest -v
```

Run both commands in each environment.

## Expected results

| Call | 1.4.0 sends | 1.4.1 sends |
| --- | --- | --- |
| returns-desk | return_immediately=true, text/plain | return_immediately=true, text/plain |
| order-status | **return_immediately=true, text/plain** | return_immediately=false, application/json |
| returns-desk | return_immediately=true, text/plain | return_immediately=true, text/plain |

On 1.4.0 the transport received the caller's own object, and the caller's request had a configuration afterwards. On 1.4.1 it received a copy, and the caller's request was unchanged.

## Tests

Five tests, chosen by the installed version: the first client's settings, each client's own defaults (1.4.1 and later), the unchanged caller request (1.4.1 and later), the leak (1.4.0 only), and an exact match with the recording for the installed version. Recorded: 1.4.0 ran 3 and skipped 2; 1.4.1 ran 4 and skipped 1; all passed.

## Limitations

- The fake transport shows what each client sent, not how a remote agent responds.
- Streaming clients take the same copy in 1.4.1 but are not exercised here.
- Push notification configuration, which leaked the same way on 1.4.0, is not configured in the probe.
