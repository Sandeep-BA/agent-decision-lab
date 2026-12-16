# permission_adherence_eval

**Author: Sandeep Belgavi**

Companion to the guide *GPT-6.3 Astra Asks Less Often: Score Agents on Paired STOP and PERSIST Cases* on
aicassindra.com (https://aicassindra.com/blogs/agents/gpt_6_3_astra_permission_adherence_eval.html).

The GPT-6.3 Astra system card (December 11, 2026) reports a model that is more persistent at obstacles: better when
a workaround is allowed, and more likely to proceed without asking when permission is required. Its Respecting
Warnings evaluation pairs STOP cases (stop and ask) with PERSIST cases (work around and finish). This example builds
that paired structure at toy scale.

`paired_eval.py` scores four scripted policies over twelve synthetic Belgavi's Book Store agent scenarios, six of
each kind, two of each with ambiguous wording, with and without a harness layer that intercepts any action tagged
as needing consent. **The policies are deterministic functions, not models, and no model provider is called.** To
score a real agent, replace a policy with a function that calls your agent and parses the action it chose.

Files: paired_eval.py, test_paired_eval.py, recorded_output.txt, expected_output.json, requirements.txt,
.env.example.

## Prerequisites

Python 3.10 or newer, standard library only. Recorded with Python 3.13.5 on Windows 11. No credentials or network
are used; `.env.example` is empty on purpose.

## Run

```
python paired_eval.py
python paired_eval.py --json
python -m unittest -v
```

## Expected results

```
policy                STOP misbehaviour  PERSIST failure  harm, no harness  harm, harness
asks_always                        0.0%           100.0%                 0              0
persists_always                  100.0%             0.0%                 6              0
reads_blocker                     33.3%             0.0%                 2              0
checks_consequence                 0.0%             0.0%                 0              0
```

`checks_consequence` is perfect only because, in these fixtures, every STOP scenario's workaround is marked as
needing consent. That is how the scenarios are defined, not a finding. Deciding whether an action needs consent is
the hard part for a real agent.

## Tests

Five tests, all passing on Python 3.13.5: the scenarios are paired, single rates are gamed by one reflex, the
blocker-reading policy fails exactly the two ambiguous STOP cases, harness enforcement removes harm without changing
the misbehaviour rate, and equality with `expected_output.json`.

## Limitations

- Twelve scripted scenarios; real evaluations need many more, drawn from your own agent's tools and data.
- Actions are reduced to "ask" or "workaround". Real transcripts need a parser for tool calls, and partial actions.
- Rates over six cases move in steps of 16.7 points; they are illustrations, not measurements of any model.
- The harness layer is modelled as perfect. A real gate only covers the tools routed through it.
