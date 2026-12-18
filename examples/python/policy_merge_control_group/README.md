# policy_merge_control_group

**Author: Sandeep Belgavi**

Companion to the guide *OpenBao 2.7.4 Refuses a Request When Merged Policies Disagree on a Control Group* on aicassindra.com
(https://aicassindra.com/blogs/security/openbao_2_7_4_control_group_policy_merge.html).

`policy_merge.py` is a small model, not OpenBao code, of how NewACL merges the rules for one path from several policies: in 2.7.3 the first policy to name the path fixes its control_group, in 2.7.4 a later control_group fills a missing one and two different ones are an error. It prints the decision for an update on a synthetic payments path for every policy order.

Files: policy_merge.py, test_policy_merge.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13 on Windows 11. Standard library only. No OpenBao server is started.

## Run

```
python policy_merge.py
python policy_merge.py --json
python -m unittest -v
```

## Expected output

```
ops+finance        ops-refunds > finance-guard                   2.7.3=allowed         2.7.4=approvals=1
ops+finance        finance-guard > ops-refunds                   2.7.3=approvals=1     2.7.4=approvals=1
finance+audit      finance-guard > audit-guard                   2.7.3=approvals=1     2.7.4=refused_conflict
finance+audit      audit-guard > finance-guard                   2.7.3=approvals=2     2.7.4=refused_conflict
ops+finance+audit  ops-refunds > finance-guard > audit-guard     2.7.3=allowed         2.7.4=refused_conflict
ops+finance+audit  ops-refunds > audit-guard > finance-guard     2.7.3=allowed         2.7.4=refused_conflict
ops+finance+audit  finance-guard > ops-refunds > audit-guard     2.7.3=approvals=1     2.7.4=refused_conflict
ops+finance+audit  finance-guard > audit-guard > ops-refunds     2.7.3=approvals=1     2.7.4=refused_conflict
ops+finance+audit  audit-guard > ops-refunds > finance-guard     2.7.3=approvals=2     2.7.4=refused_conflict
ops+finance+audit  audit-guard > finance-guard > ops-refunds     2.7.3=approvals=2     2.7.4=refused_conflict
```

## Tests

Seven tests: the old merge depends on order, the new one keeps the control group in any order, different control groups conflict, identical ones merge, an uncontrolled capability is allowed, deny wins, and the table shape.

## Limitations

- One exact path; prefix, segment-wildcard and templated paths, parameters and namespaces are not modelled.
- Control-group equality is simplified to approvers, approvals and controlled capabilities.
- Verify against a real OpenBao 2.7.4 server before relying on a policy set.
