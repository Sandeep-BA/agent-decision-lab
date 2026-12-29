# list_position_references

**Author: Sandeep Belgavi**

Companion to the guide *The Second One: Resolve List Picks Against What the Person Saw* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_list_position_references.html).

`refs.py` shows a list of five cases, changes it in six ways before the answer arrives, and resolves the number that a person gave with three strategies. `ShownLists` is a small store for labels such as B2.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: refs.py, test_refs.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only.

## Run

```
python refs.py
python -m unittest -v
```

## Expected output

`expected_output.txt`: the position in the current list picks another case after a new entry on top; the position in the shown list never does.

## Tests

Five tests: wrong picks by current position, no wrong case by shown position, when the check asks, unique labels, and cases that are gone or changed.

## Limitations

- One change between the list and the answer.
- No model is called; reading "the second one" as the number 2 is not tested.
- The labels live in memory; a real service stores them with the conversation.
