# fastapi_auto_head

**Author: Sandeep Belgavi**

Companion to the guide *FastAPI 0.170 Answers HEAD by Running Your GET Handler* on aicassindra.com
(https://aicassindra.com/blogs/networking/fastapi_0_170_automatic_head.html).

`probe.py` builds one application and sends HEAD, GET and other requests inside the process. It records the status, the headers and which functions ran. Two recorded versions are included.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: probe.py, measured_0.169.1.json, measured_0.170.1.json, test_measured.py, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer (recorded with 3.13) and the packages in requirements.txt. For a comparison, a second environment with FastAPI 0.169.1.

## Run

```
python -m unittest -v
pip install -r requirements.txt
python probe.py
```

## Expected output

The two recorded files: HEAD gives 405 in 0.169.1. In 0.170.1 it gives 200 and runs the dependency, the handler and the background task.

## Tests

Six tests read the recorded runs: what HEAD runs, a one-time link, a rule for GET only, streams, explicit HEAD routes with the Allow header, and status 205.

## Limitations

- In-process test client; no server, proxy or cache was involved.
- The key is random and new for every run.
- Mounted applications and static files were not tested.
