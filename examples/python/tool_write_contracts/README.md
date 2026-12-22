# tool_write_contracts

**Author: Sandeep Belgavi**

Companion to the guide *Set, Add or Conditional Set: Pick the Write Contract of an Agent Tool* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_tool_write_contract_set_add_conditional.html).

`contracts.py` replays one agent tool call and one person edit on the return window of a book order under five write contracts: set, add, add with a request id, conditional set, and conditional set with a request id. A reply or a request can be lost, and the agent can retry. `simulate` is a pure function, and `Store` implements the same contracts in SQLite.

Files: contracts.py, test_contracts.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13 on Windows 11.

## Run

```
python contracts.py
python -m unittest -v
```

## Expected output

```
on conflict: stop
  reply lost, retry at once: set=37/37 correct; add=44/37 applied_twice; add_once=37/37 correct; set_if=37/37 correct (unclear: agent); set_if_once=37/37 correct
  request lost, retry: set=37/37 correct; add=37/37 correct; add_once=37/37 correct; set_if=37/37 correct; set_if_once=37/37 correct
  retry after a newer write: set=37/51 update_lost; add=58/51 applied_twice; add_once=51/51 correct; set_if=51/51 correct (unclear: agent); set_if_once=51/51 correct
  both read, then both write: set=44/51 update_lost; add=51/51 correct; add_once=51/51 correct; set_if=37/51 refused_and_reported; set_if_once=37/51 refused_and_reported
  both read, both write, retry: set=37/51 update_lost; add=58/51 applied_twice; add_once=51/51 correct; set_if=37/51 refused_and_reported (unclear: agent); set_if_once=37/51 refused_and_reported
on conflict: reread
  reply lost, retry at once: set=37/37 correct; add=44/37 applied_twice; add_once=37/37 correct; set_if=44/37 applied_twice; set_if_once=37/37 correct
  request lost, retry: set=37/37 correct; add=37/37 correct; add_once=37/37 correct; set_if=37/37 correct; set_if_once=37/37 correct
  retry after a newer write: set=37/51 update_lost; add=58/51 applied_twice; add_once=51/51 correct; set_if=58/51 applied_twice; set_if_once=51/51 correct
  both read, then both write: set=44/51 update_lost; add=51/51 correct; add_once=51/51 correct; set_if=51/51 correct; set_if_once=51/51 correct
  both read, both write, retry: set=37/51 update_lost; add=58/51 applied_twice; add_once=51/51 correct; set_if=58/51 applied_twice; set_if_once=51/51 correct
```

## Tests

Six tests: the scenario tables for both reactions to a conflict, the request-id contracts on 1500 random timelines (seed 22), agreement between the SQLite store and the model on 1500 random timelines (seed 23), and input validation.

## Limitations

- One field, one agent, one person and at most one retry; whole minutes on one clock.
- The request-id table is kept forever here; a real one needs an expiry longer than the longest retry.
- No model is called; the tool call is fixed.
