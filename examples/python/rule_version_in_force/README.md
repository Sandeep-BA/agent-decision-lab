# rule_version_in_force

**Author: Sandeep Belgavi**

Companion to the guide *Let the Order Date Pick the Rule Version, Not the Agent* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_rule_version_in_force_on_date.html).

`rules.py` stores rule versions on two time lines in SQLite: the dates a value applies to, and the dates between which the system believed it. A fixed table names the case date that selects the version. Old decisions can be replayed with the knowledge of their own day, and a correction lists the decisions it touches.

Files: rules.py, test_rules.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13 on Windows 11.

## Run

```
python rules.py
python -m unittest -v
```

## Expected output

```
governing date              CASE-9401         CASE-9402         CASE-9403         CASE-9404
ordered_on           30        accept  14        accept  30        accept  14        refuse
delivered_on         30        accept  14        accept  14        refuse  14        refuse
requested_on         14        refuse  14        accept  14        refuse  14        refuse
decided_on           14        refuse  14        accept  14        refuse  14        refuse

correction
decided 12-14:      {'case': 'CASE-9405', 'limit': 10, 'version_from': '2026-12-01', 'days_used': 12, 'outcome': 'refuse'}
replay as of 12-14: {'case': 'CASE-9405', 'limit': 10, 'version_from': '2026-12-01', 'days_used': 12, 'outcome': 'refuse'}
with the correction: {'case': 'CASE-9405', 'limit': 14, 'version_from': '2026-12-01', 'days_used': 12, 'outcome': 'accept'}
decisions to review: [('CASE-9405', 10, 14, 'refuse')]
rows kept: 4 gaps: []
```

## Tests

Seven tests: the order date decides, the boundary day has one version, a missing period is an error, a version is invisible before it was known, a correction keeps the replay and lists the case, and random publishing never leaves a hole or overlap.

## Limitations

- Dates only; a rule that changes at an hour of the day needs a time zone decision as well.
- One writer at a time, as SQLite gives it. On PostgreSQL an exclusion constraint should guard the periods.
- No model is called.
