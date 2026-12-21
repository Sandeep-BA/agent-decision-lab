# case_checkout_takeover

**Author: Sandeep Belgavi**

Companion to the guide *A Person and an Agent on the Same Case: Check-Out Leases and Takeover* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_case_checkout_person_takeover.html).

`checkout.py` compares three ownership policies for one help-desk case on a timeline of whole minutes: a check at the start only, a holder name with a lease, and a fenced check-out whose epoch every write must carry. `simulate` is a pure function, and `Store` implements the fenced policy in SQLite with one conditional statement per write.

Files: checkout.py, test_checkout.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13 on Windows 11.

## Run

```
python checkout.py
python -m unittest -v
```

## Expected output

```
person takes over during the model call
  start_check  accepted 2 rejected 0  stale accepted 1  person overwritten 1  <- problem
  lease        accepted 1 rejected 1  stale accepted 0  person overwritten 0
  fenced       accepted 1 rejected 1  stale accepted 0  person overwritten 0
agent paused past its lease, second instance took the case
  start_check  accepted 2 rejected 0  stale accepted 1  person overwritten 0  <- problem
  lease        accepted 2 rejected 0  stale accepted 1  person overwritten 0  <- problem
  fenced       accepted 1 rejected 1  stale accepted 0  person overwritten 0
agent finishes before the person arrives
  start_check  accepted 2 rejected 0  stale accepted 0  person overwritten 0
  lease        accepted 2 rejected 0  stale accepted 0  person overwritten 0
  fenced       accepted 2 rejected 0  stale accepted 0  person overwritten 0
lease shorter than the model call, no renewal
  start_check  accepted 1 rejected 0  stale accepted 0  person overwritten 0
  lease        accepted 0 rejected 1  stale accepted 0  person overwritten 0
  fenced       accepted 0 rejected 1  stale accepted 0  person overwritten 0
lease shorter than the model call, renewed
  start_check  accepted 1 rejected 0  stale accepted 0  person overwritten 0
  lease        accepted 1 rejected 0  stale accepted 0  person overwritten 0
  fenced       accepted 1 rejected 0  stale accepted 0  person overwritten 0
SQLite store, first scenario: ([True, False], [(5, 'Geetha', 2)])
```

## Tests

Six tests: the scenario table, a person edit that survives under fencing, the stale epoch as the only difference between lease and fenced, renewal during a long call, agreement between the SQLite store and the simulation on 2000 random timelines (seed 21), and input validation.

## Limitations

- One case, one person and at most two agent instances; whole minutes on one exact clock.
- A real store compares leases with its own clock and needs a margin for network delay.
- No model is called; the model call is a fixed duration.
