# LangGraph Message Ids Before Save

Author: **Sandeep Belgavi**.

Original teaching example, companion to *LangGraph 1.2.25 Assigns Message IDs Before Saving: Stable Stream and Replay IDs* (https://aicassindra.com/blogs/agents/langgraph_1_2_25_message_ids_before_save.html).

`example.py` builds a one-node graph that returns a plain role/content dict, streams it with an in-memory checkpointer, compares the streamed reply id with the saved id, then replays from the input checkpoint and checks which ids survived. Run it once in an environment pinned to langgraph 1.2.24 and once with 1.2.25.

## Prerequisites

CPython 3.11 or newer and one of the pinned environments. No model is called and nothing leaves the machine.

## Commands

From this directory:

```text
python -m venv .venv-1.2.25 && .venv-1.2.25/Scripts/activate   # or: source .venv-1.2.25/bin/activate
pip install -r requirements-1.2.25.txt
python example.py
python -m unittest -v test_example.py
# repeat with requirements-1.2.24.txt in a second environment
```

## Expected output

`expected-1.2.24.json`: the streamed reply has no id, so it cannot equal the saved id, and a replay from the input checkpoint gives the user message a new id. `expected-1.2.25.json`: the streamed id equals the saved id and the user message keeps its id across the replay. In both versions the reply gets a new id on replay, because the node runs again and produces a new message.

## Limitations

One graph shape, one checkpointer, Python only. The pull request notes that LangGraph JavaScript needs the same change separately. Writes saved by older versions are not covered. All data is synthetic. Views are my own and do not represent any employer, past or present.

## Configuration

`.env.example` documents the settings; this example needs none.
