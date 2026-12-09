"""Offline exposure check for the December 2026 Redis and Valkey security releases. Author: Sandeep Belgavi.

Reads text captured from a deployment (INFO server, ACL LIST, SENTINEL CONFIG GET, sentinel.conf) and
reports which of the published preconditions hold. It never connects to a server and runs no exploit.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

# First patched release per line, from the release notes of December 8 (Redis) and 9 (Valkey), 2026.
FIXED = {
    "redis": {"8.12": "8.12.2", "8.10": "8.10.5", "8.8": "8.8.6", "8.6": "8.6.10", "8.4": "8.4.10", "8.2": "8.2.13"},
    "valkey": {"9.2": "9.2.2", "8.1": "8.1.13", "8.0": "8.0.14", "7.2": "7.2.17"},
}
SUSPICIOUS_SENTINEL_DIRECTIVES = ("client-reconfig-script", "notification-script", "dir", "logfile", "user")


def vtuple(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in v.split("."))


def server_version(info: str) -> tuple[str, str]:
    m = re.search(r"^valkey_version:(\S+)", info, re.M)
    if m:
        return "valkey", m.group(1)
    m = re.search(r"^redis_version:(\S+)", info, re.M)
    if not m:
        raise ValueError("no redis_version or valkey_version in INFO server output")
    return "redis", m.group(1)


def version_status(product: str, version: str) -> str:
    line = ".".join(version.split(".")[:2])
    fixed = FIXED[product].get(line)
    if fixed is None:
        return "no_patched_release_listed_for_this_line"
    return "patched" if vtuple(version) >= vtuple(fixed) else f"upgrade_to_{fixed}"


def parse_acl_list(text: str) -> dict[str, list[str]]:
    users = {}
    for line in text.splitlines():
        line = line.strip().strip('"')
        if not line.startswith("user "):
            continue
        parts = line.split()
        # Selectors in parentheses apply alongside the root rules; this check reads the root rules only.
        root = re.sub(r"\([^)]*\)", "", " ".join(parts[2:])).split()
        users[parts[1]] = root
    return users


def can_publish_anywhere(rules: list[str]) -> bool:
    allowed = False
    for r in rules:
        if r in ("allchannels", "&*"):
            allowed = True
        elif r == "resetchannels":
            allowed = False
    return allowed


def may_publish_hello(rules: list[str]) -> bool:
    channels = []
    for r in rules:
        if r == "resetchannels":
            channels = []
        elif r == "allchannels":
            channels.append("*")
        elif r.startswith("&"):
            channels.append(r[1:])
    return any(c in ("*", "__sentinel__:hello") or (c.endswith("*") and "__sentinel__:hello".startswith(c[:-1]))
               for c in channels)


def may_script_debug(rules: list[str]) -> bool:
    allowed = False
    for r in rules:
        if r in ("+@all", "allcommands", "+@scripting", "+script", "+script|debug"):
            allowed = True
        elif r in ("-@all", "nocommands", "-@scripting", "-script", "-script|debug"):
            allowed = False
    return allowed


def default_user_open(rules: list[str]) -> bool:
    return "on" in rules and "nopass" in rules


def sentinel_findings(config_get: dict, conf_text: str, baseline: set[str]) -> dict:
    hostnames = config_get.get("resolve-hostnames") == "yes" and config_get.get("announce-hostnames") == "yes"
    unknown = []
    for line in conf_text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s in baseline:
            continue
        directive = s.split()[0]
        if directive in SUSPICIOUS_SENTINEL_DIRECTIVES or (directive == "sentinel" and len(s.split()) > 1
                                                           and s.split()[1] in ("client-reconfig-script", "notification-script")):
            unknown.append(s)
    return {"hostname_mode_on": hostnames, "unexpected_lines": unknown}


def assess(deployment: dict) -> dict:
    product, version = server_version(deployment["info_server"])
    users = parse_acl_list(deployment["acl_list"])
    admins = set(deployment.get("admins", []))  # administrators are trusted by definition
    trusted_hello = admins | {deployment.get("sentinel_user")}
    report = {
        "name": deployment["name"],
        "product": product,
        "version": version,
        "version_status": version_status(product, version),
        "users_publish_hello": sorted(u for u, r in users.items() if may_publish_hello(r) and u not in trusted_hello),
        "users_publish_any_channel": sorted(u for u, r in users.items() if can_publish_anywhere(r) and u not in admins),
        "users_script_debug": sorted(u for u, r in users.items() if may_script_debug(r) and u not in admins),
        "default_user_open": default_user_open(users.get("default", [])),
    }
    if "sentinel" in deployment:
        s = deployment["sentinel"]
        report["sentinel"] = sentinel_findings(s["config_get"], s["conf"], set(s.get("baseline", [])))
    actions = []
    if report["version_status"] != "patched":
        actions.append("upgrade: " + report["version_status"].replace("_", " "))
    for u in report["users_publish_hello"]:
        actions.append(f"ACL SETUSER {u} resetchannels <only the channels it uses>")
    for u in report["users_script_debug"]:
        actions.append(f"ACL SETUSER {u} -script|debug")
    if report["default_user_open"]:
        actions.append("ACL SETUSER default off (test in staging first)")
    if report.get("sentinel", {}).get("unexpected_lines"):
        actions.append("inspect sentinel.conf: lines not in the baseline")
    report["actions"] = actions
    report["exposed"] = bool(actions)
    return report


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "fixtures.json"
    print(json.dumps([assess(d) for d in json.loads(path.read_text(encoding="utf-8"))], indent=2))
