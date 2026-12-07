"""Independent restatement of the SGLang v1.0.0 route auth table. Author: Sandeep Belgavi.

Written from the v1.0.0 release notes, pull request #49896 and the tagged
auth module; it is not SGLang code and can drift from it. Describes v1.0.0 only.
"""
DESCRIBES = "SGLang v1.0.0"
LEVELS = ("normal", "admin_optional", "admin_force")


def decide(level, api_key, admin_key, presented):
    """Return 200, 401 or 403 for one request. Keys are None when not configured."""
    if level not in LEVELS:
        raise ValueError(level)
    if level == "admin_force":
        if not admin_key:
            return 403
        return 200 if presented == admin_key else 401
    if level == "admin_optional":
        if admin_key:
            return 200 if presented == admin_key else 401
        if api_key:
            return 200 if presented == api_key else 401
        return 200
    if api_key:
        return 200 if presented == api_key else 401
    return 200


def check_config(api_key_set, admin_key_set):
    """Findings for a deployment's key configuration."""
    findings = []
    if admin_key_set and not api_key_set:
        findings.append("error: admin key without API key leaves inference routes open")
    if not admin_key_set:
        findings.append("warning: no admin key, so every admin-force route returns 403 (weight updates, LoRA loading, profiling)")
    if not api_key_set and not admin_key_set:
        findings.append("error: no keys, inference and admin-optional routes are open")
    return findings


def expected_matrix(api_key, admin_key):
    """Expected status per (level, credential) for the probe."""
    creds = {"none": None, "api_key": api_key, "admin_key": admin_key}
    return {(lvl, name): decide(lvl, api_key, admin_key, tok) for lvl in LEVELS for name, tok in creds.items()}
