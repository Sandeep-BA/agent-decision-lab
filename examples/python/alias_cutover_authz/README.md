# alias_cutover_authz

**Author: Sandeep Belgavi**

Companion to the guide *Weaviate 1.41.1 Checks Both Collections Before an Alias Moves* on aicassindra.com
(https://aicassindra.com/blogs/ai/weaviate_1_41_1_alias_repoint_permission.html).

Weaviate 1.41.1 (2026-12-04) checks `update_aliases` on the alias's current collection as well as on the new
target before an alias moves (pull request 13995). This example models that rule offline and wraps it in a
guarded cutover: a narrow release role, an object-count check, probe queries and an audit record.

- `cutover.py`: `can_repoint` (pre-fix and 1.41.1 behaviour), `contains_fix` (releases that contain the fix by tag
  ancestry: 1.40.9 and later 1.40 releases, 1.41.1 and later; no 1.39 release) and `cutover`.
- `fixtures.json`: synthetic Belgavi's Book Store collections (`Books_v3`, `Books_v4`, a partial `Books_v5_partial`,
  `Scratch_tmp`), four roles and five attempts.
- `demo.py`: replays the attempts. `expected_output.json` is its output.
- `test_cutover.py`: tests the rule, the denial message and the cutover guards.

## Prerequisites

Python 3.11 or newer, standard library only. Tested with Python 3.13. No Weaviate server is contacted.

## Run

```
python demo.py
python -m unittest -v
```

| Role | Server | Repoint `Books` to | Result |
| --- | --- | --- | --- |
| scratch role (`Scratch_*`) | pre-fix | `Scratch_tmp` | allowed |
| scratch role (`Scratch_*`) | 1.41.1 | `Scratch_tmp` | 403, names `Scratch_tmp` only |
| role with `*` | 1.41.1 | `Scratch_tmp` | allowed: a wildcard grant defeats the check |
| `catalog-release` (`Books_*`) | 1.41.1 | `Books_v5_partial` | refused by the count check |
| `catalog-release` (`Books_*`) | 1.41.1 | `Books_v4` | moved, rollback target `Books_v3` |

## Limitations

- A model of the authorization order read from the Weaviate source and pull requests, not a client for a server.
  Real permissions also have alias and collection filters with their own matching rules.
- Backup restore recreating aliases without an alias permission check (still open upstream) is not modelled.
- The pre-fix behaviour is modelled as "new target only", which is what the fix's added check implies.
