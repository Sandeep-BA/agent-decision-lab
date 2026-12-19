# kubernetes_watch_relist

**Author: Sandeep Belgavi**

Companion to the guide *A Kubernetes Watch Can Skip Deletes: Handle 410 Gone With a Relist and a Diff* on aicassindra.com
(https://aicassindra.com/blogs/distributed/kubernetes_watch_410_gone_relist_deletes.html).

`watch_model.py` is a small deterministic model of the documented list and watch contract: a server that retains a fixed number of events and answers 410 for older versions, and a client that relists by merging or by replacing. It also shows bookmarks with a quiet selector.

Files: watch_model.py, test_watch_model.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13 on Windows 11.

## Run

```
python watch_model.py
python -m unittest -v
```

## Expected output

```
history keeps 5 events
merge    events during outage=3   watch resumed     ghosts=[] deletes handled=['DELETED']
merge    events during outage=5   watch resumed     ghosts=[] deletes handled=['DELETED']
merge    events during outage=6   relist after 410  ghosts=['worker-b'] deletes handled=[]
merge    events during outage=12  relist after 410  ghosts=['worker-b'] deletes handled=[]
replace  events during outage=3   watch resumed     ghosts=[] deletes handled=['DELETED']
replace  events during outage=5   watch resumed     ghosts=[] deletes handled=['DELETED']
replace  events during outage=6   relist after 410  ghosts=[] deletes handled=['DELETED (from diff)']
replace  events during outage=12  relist after 410  ghosts=[] deletes handled=['DELETED (from diff)']
quiet selector, bookmarks=False reconnects=6 relists=3
quiet selector, bookmarks=True  reconnects=6 relists=0
```

## Tests

Six tests: a short outage replays the delete, merging after 410 keeps a ghost, replacing produces the delete, bookmarks avoid relists for a quiet selector, replace converges under random changes, and a create and delete inside the gap is never seen.

## Limitations

- This is a model, not client-go, and it talks to no cluster.
- History is bounded by event count here; etcd keeps it by time, five minutes by default.
- Paging, the watch cache and streaming lists are not modelled.
