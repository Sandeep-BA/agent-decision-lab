# bounded_context_agents

**Author: Sandeep Belgavi**

Companion to the guide *One Agent per Bounded Context: Context Maps for Multi-Agent Systems* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_per_bounded_context_context_map.html).

`context_map.py` holds a small context map for a fictional book store's help desk as data: four contexts (customer
care, returns, fulfilment, billing), the published messages (`ReturnAuthorized`, `ParcelReceived`, `RefundIssued`,
`CaseUpdate`) and the arrows that say which context may send which message to which. `check()` validates every
message that crosses a boundary: the arrow must exist, the body must be a structured message with the published
fields and types, unknown fields are rejected and named when they use another context's term, and two domain rules
apply (published condition codes, positive authorized amounts).

`synthetic_messages.json` is a synthetic log of ten cross-context messages of the kind a single do-everything agent
produces: prose instead of a message, a parcel value inside a returns authorization, an orchestrator authorizing a
return itself. Replaying it shows which ones a boundary would have stopped.

Files: context_map.py, synthetic_messages.json, test_context_map.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13.5 on Windows 11. Standard library only. No model provider: the agents
are represented only by the messages they send.

## Run

```
python context_map.py
python context_map.py --json
python -m unittest -v
```

## Expected output

`expected_output.txt` holds the full replay. The last line is:

```
6 of 10 messages rejected at a boundary
```

## Tests

Eight tests, all passing on Python 3.13.5: valid messages cross, a foreign term is named, prose is rejected, an
unpublished condition code is rejected, the orchestrator has no arrow to authorize returns, a string amount is
rejected, the replay rejects 6 of 10, and every arrow connects known contexts.

## Limitations

- The schemas are hand-written type checks, not JSON Schema; a real system should publish versioned JSON Schemas.
- Foreign-term detection is a substring match on field names, a heuristic for review, not a proof.
- The message log is synthetic. It illustrates the failure shapes the guide describes; it is not data from any system.
