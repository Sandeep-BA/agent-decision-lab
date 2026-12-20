# field_source_precedence

**Author: Sandeep Belgavi**

Companion to the guide *Stop an Agent Overwriting Fields That a Person Already Corrected* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_field_source_precedence_human_edits.html).

`fields.py` stores a source next to each field value and ranks the sources per field. A weaker source leaves a suggestion instead of overwriting. It also replays five nightly agent runs over 1,000 synthetic cases under last write wins and under precedence.

Files: fields.py, test_fields.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13 on Windows 11.

## Run

```
python fields.py
python -m unittest -v
```

## Expected output

```
agent fills category        applied
person corrects it          applied
agent runs again            suggested
agent agrees                unchanged
person clears language      applied
agent wants to refill it    suggested
person types parcel status  applied
carrier import arrives      applied
category                    ('damaged', 'person')
language                    (None, 'person')
parcel_status               ('delivered', 'import')
release category, agent again: True applied

nightly agent run over 1000 cases, 5 nights
last_write   {'corrections': 152, 'kept': 0, 'cleared': 30, 'cleared_still_empty': 0, 'open_suggestions': 0}
precedence   {'corrections': 152, 'kept': 152, 'cleared': 30, 'cleared_still_empty': 30, 'open_suggestions': 152}
```

## Tests

Nine tests: corrections and deliberate blanks survive, equal values make no suggestion, ranks differ per field, a release hands the field back, a stale suggestion cannot be accepted, and the nightly counts.

## Limitations

- The correction rate in the simulation is an input, not a measurement of real agents.
- Actors are plain strings; a real system takes them from the authenticated session.
- Values are short strings; merging long text is a different problem.
