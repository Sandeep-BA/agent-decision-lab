"""Merge ACL rules for one path from several policies, the OpenBao 2.7.3 way and the 2.7.4 way.

Author: Sandeep Belgavi. Companion to the aicassindra.com guide on OpenBao 2.7.4 (GHSA-w9fh-5cq3-gq56).

This is a small model, not OpenBao code. It follows the merge in internal/vault/policy/acl.go NewACL for one
exact path:
  * 2.7.3: the first policy that names the path creates the merged rule, including its control_group. Later
    policies add capabilities but never touch the control_group, so whether an approval is required depends on
    which policy was merged first.
  * 2.7.4: a later policy's control_group fills a missing one, and two different control_groups for the same
    path are an error, so the token gets no ACL and the request is refused.
Policies, groups and paths are synthetic (a Belgavi's Book Store payments engine).
"""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, field
from itertools import permutations


@dataclass(frozen=True)
class ControlGroup:
    approvers: tuple[str, ...]
    approvals: int = 1
    controlled: tuple[str, ...] = ('update',)


@dataclass
class Rule:
    policy: str
    path: str
    capabilities: frozenset[str]
    control_group: ControlGroup | None = None


@dataclass
class Merged:
    capabilities: set[str] = field(default_factory=set)
    control_group: ControlGroup | None = None
    granted_by: list[str] = field(default_factory=list)
    cg_from: str | None = None


class MergeConflict(Exception):
    pass


def merge(rules: list[Rule], version: str) -> Merged:
    if version not in ('2.7.3', '2.7.4'):
        raise ValueError('version must be 2.7.3 or 2.7.4')
    out: Merged | None = None
    for r in rules:
        if out is None:
            out = Merged(set(r.capabilities), r.control_group, [r.policy], r.policy if r.control_group else None)
            continue
        if 'deny' in out.capabilities:
            continue
        if 'deny' in r.capabilities:
            out.capabilities = {'deny'}
            out.granted_by.append(r.policy)
            continue
        out.capabilities |= r.capabilities
        out.granted_by.append(r.policy)
        if version == '2.7.4' and r.control_group is not None:
            if out.control_group is not None and out.control_group != r.control_group:
                raise MergeConflict(f'conflicting control_group permissions for {r.path!r}: '
                                    f'{out.cg_from} conflicts with {r.policy}, please resolve')
            if out.control_group is None:
                out.control_group, out.cg_from = r.control_group, r.policy
    assert out is not None, 'no rules'
    return out


def decide(rules: list[Rule], version: str, op: str) -> str:
    """'allowed', 'approvals=N', 'denied' or 'refused_conflict' for one operation on the path."""
    try:
        m = merge(rules, version)
    except MergeConflict:
        return 'refused_conflict'
    if 'deny' in m.capabilities or op not in m.capabilities:
        return 'denied'
    if m.control_group and op in m.control_group.controlled:
        return f'approvals={m.control_group.approvals}'
    return 'allowed'


PATH = 'payments/refunds/issue'
FINANCE = ControlGroup(('finance-approvers',), 1)
FINANCE_TWO = ControlGroup(('finance-approvers',), 2)
OPS = Rule('ops-refunds', PATH, frozenset({'read', 'update'}))
FIN = Rule('finance-guard', PATH, frozenset({'update'}), FINANCE)
FIN2 = Rule('audit-guard', PATH, frozenset({'update'}), FINANCE_TWO)


def table() -> list[dict]:
    rows = []
    for name, rules in (('ops+finance', [OPS, FIN]), ('finance+audit', [FIN, FIN2]), ('ops+finance+audit', [OPS, FIN, FIN2])):
        for order in permutations(rules):
            rows.append({'set': name, 'order': ' > '.join(r.policy for r in order),
                         '2.7.3': decide(list(order), '2.7.3', 'update'),
                         '2.7.4': decide(list(order), '2.7.4', 'update')})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args()
    rows = table()
    if args.json:
        print(json.dumps(rows, indent=1))
        return
    for r in rows:
        print(f"{r['set']:<18} {r['order']:<45} 2.7.3={r['2.7.3']:<15} 2.7.4={r['2.7.4']}")


if __name__ == '__main__':
    main()
