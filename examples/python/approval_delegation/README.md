# approval_delegation

**Author: Sandeep Belgavi**

Companion to the guide *Approval Delegation: Who May Approve When the Approver Is Away* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_approval_delegation_chains.html).

`delegation.py` finds the person who may approve a refund when approval rights were delegated for a range of days and up to a limit. A naive resolver follows names and trusts the last limit. A checked resolver takes the smallest limit in the chain and sends circles, long chains and the requester to a queue. A separate function audits every answer.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: delegation.py, vectors.json, test_delegation.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only.

## Run

```
python delegation.py
python -m unittest -v
python delegation.py --vectors > vectors.json
```

## Expected output

`expected_output.txt`: six record sets on day 8 with both resolvers, one chain on four days, and the number of settings with a violation: 24 of 180 for the naive resolver, none for the checked one.

## Tests

Eight tests: the audit over all settings, the smallest limit, the circle, the requester, dates and depth, invalid settings, and `vectors.json` is current.

## Limitations

- One owner and at most one active delegation per person.
- Dates and limits only. Scope, revocation and time zones are described in the guide and are not modelled.
- The 180 settings were chosen to include awkward cases; 24 is a count of this grid, not a rate.
