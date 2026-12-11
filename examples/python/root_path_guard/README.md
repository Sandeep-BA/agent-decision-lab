# root_path_guard

**Author: Sandeep Belgavi**

Companion to the guide *vLLM 0.35.0: A root_path Prefix Check That Let Requests Skip the API Key* on aicassindra.com
(https://aicassindra.com/blogs/security/vllm_0_35_root_path_auth_bypass.html).

`guard_probe.py` mounts a small Starlette app with an API-key middleware that decides which paths are protected. It compares a guard that strips root_path with str.removeprefix against one that matches whole path segments, for several root_path values, and records what the router actually served.

Files: guard_probe.py, test_guard.py, expected_output.json.

## Prerequisites

Python 3.11 or newer; tested with Python 3.13 on Windows. Pinned packages in requirements.txt. vLLM is not installed or run.

## Run

```
pip install -r requirements.txt
python guard_probe.py
python -m unittest -v
```

## Expected results

With root_path "/v" and "/v1/", the removeprefix guard returned 200 for /v1/models without a key while the segment guard returned 401. For the other root_path values both guards agree.

## Tests

The tests check the string-prefix bypass, the trailing-slash root_path, that a root_path on a segment boundary stays guarded, an unguarded route, and the recorded table.

## Limitations

- This is a model of the mechanism in Starlette 1.10.0, not a copy of vLLM code.
- Upgrade vLLM to 0.35.0 or later; this example does not patch vLLM.
