# smolagents_ui_sessions

**Author: Sandeep Belgavi**

Companion to the guide *smolagents 1.26.2 Gives Each GradioUI Session Its Own Agent* on aicassindra.com
(https://aicassindra.com/blogs/agents/smolagents_1_26_2_gradio_session_isolation.html).

`probe.py` starts `GradioUI` on 127.0.0.1 with a scripted model and connects two clients. It records what the second session can see of the first: tasks, variables and uploaded files. No language model is called and no public link is opened.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: probe.py, measured_1.26.1.json, measured_1.26.2.json, test_measured.py, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer (recorded with 3.13), smolagents 1.26.2 and Gradio 6.34.0. For the comparison, a second environment with smolagents 1.26.1.

## Run

```
python -m unittest -v
pip install -r requirements.txt
python probe.py my_measured.json
```

## Expected output

The two recorded files: in 1.26.1 the second session sees the task, the variable and the upload name of the first; in 1.26.2 it does not.

## Tests

Four tests read the recorded runs: memory, variables, uploads, and defaults with breaking changes.

## Limitations

- A scripted model and the local executor. Remote sandboxes, authentication and Gradio access control were not tested.
- Two clients of the Python library stand for two browser tabs.
- Keep `share=False` when you change the probe; the default of 1.26.1 opens a public link.
