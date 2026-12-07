"""Classify AuthorizationPolicy rules that use trust domains, before and after Istio 1.32.1. Author: Sandeep Belgavi.

Predictions follow the text of advisory GHSA-2crx-44xc-8wq7 and the 1.32.1
release notes. The scanner reads manifests only; it does not connect to a
cluster and was not checked against a running ztunnel.
"""
import json
from pathlib import Path
from mini_yaml import load_all

TD_FIELDS = ("trustDomains", "notTrustDomains")
OTHER_FIELDS = ("principals", "notPrincipals", "namespaces", "notNamespaces", "ipBlocks", "notIpBlocks",
                "remoteIpBlocks", "notRemoteIpBlocks", "requestPrincipals", "notRequestPrincipals", "serviceAccounts", "notServiceAccounts")


def enforcement_point(policy):
    spec = policy.get("spec") or {}
    if spec.get("targetRefs") or spec.get("targetRef"):
        return "waypoint"
    return "ztunnel"   # selector, namespace-wide or root namespace, for ambient workloads without a waypoint


def _expressible_wildcard(value):
    return value == "*" or ("*" not in value[:-1])


def _after_fix(action, source):
    tds = [v for f in TD_FIELDS for v in source.get(f) or []]
    if any(not _expressible_wildcard(v) for v in tds):
        return "cannot be expressed: " + ("rule omitted" if action == "ALLOW" else "may deny more than requested, up to all traffic in scope")
    principals = source.get("principals") or []
    allowed_tds = source.get("trustDomains") or []
    if principals and allowed_tds:
        wildcard = any("*" in p for p in principals)
        none_in_domain = not any(p.split("/", 1)[0] in allowed_tds for p in principals)
        if wildcard or none_in_domain:
            return "cannot be expressed: " + ("rule omitted" if action == "ALLOW" else "may deny more than requested, up to all traffic in scope")
    return "enforced as written"


def classify_rule(action, rule):
    findings = []
    for src in (f.get("source") or {} for f in rule.get("from") or []):
        td = any(src.get(f) for f in TD_FIELDS)
        if not td:
            continue
        other = any(src.get(f) for f in OTHER_FIELDS)
        if action == "DENY":
            before = "denies more than intended: only the other source fields are enforced" if other else "never matches: the rule denies nothing"
        else:
            before = "admits callers outside the requested trust domains: only the other source fields are enforced" if other else "never matches: intended callers are not allowed"
        findings.append({"shape": "trust domain fields" + (" with other fields" if other else " only"), "before_fix": before, "after_fix": _after_fix(action, src)})
    for cond in rule.get("when") or []:
        if cond.get("key") == "source.trustDomain":
            before = "never matches: the rule denies nothing" if action == "DENY" else "rule omitted: more restrictive than requested"
            findings.append({"shape": "source.trustDomain condition", "before_fix": before, "after_fix": "enforced as written"})
    return findings


def scan_text(text, source_name):
    out = []
    for policy in load_all(text) if not text.lstrip().startswith("{") else [json.loads(text)]:
        if policy.get("kind") != "AuthorizationPolicy":
            continue
        meta, spec = policy.get("metadata") or {}, policy.get("spec") or {}
        action = spec.get("action", "ALLOW")
        point = enforcement_point(policy)
        for i, rule in enumerate(spec.get("rules") or []):
            for f in classify_rule(action, rule):
                affected = point == "ztunnel"
                out.append({"policy": f"{meta.get('namespace', 'default')}/{meta.get('name')}", "file": source_name, "rule": i, "action": action,
                            "enforced_by": point, "affected": affected, **f,
                            **({} if affected else {"before_fix": "enforced as written (not affected)", "after_fix": "enforced as written"})})
    return out


def scan_paths(paths):
    out = []
    for p in sorted(paths):
        out += scan_text(Path(p).read_text(encoding="utf-8"), Path(p).name)
    return out
