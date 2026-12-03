"""Predict which Dapr pub/sub subscriptions the 1.19.3 wildcard rules will refuse, before you upgrade.

Author: Sandeep Belgavi. Original audit aid. It encodes the rules as the Dapr 1.19.3 release notes describe
them (2 December 2026); it is not Dapr's implementation, and a running sidecar is the authority when the two
disagree. Reads a component's metadata and a list of subscriptions from JSON. Standard library only.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
WILDCARD_CHARS = set("*#+>")


def topic_set(metadata, key):
    return {t.strip() for t in metadata.get(key, "").split(",") if t.strip()}


def parse_scopes(value):
    """'app1=t1,t2;app2=t3' -> {'app1': {'t1', 't2'}, 'app2': {'t3'}}"""
    scopes = {}
    for part in filter(None, (p.strip() for p in value.split(";"))):
        app, _, topics = part.partition("=")
        scopes[app.strip()] = {t.strip() for t in topics.split(",") if t.strip()}
    return scopes


def is_wildcard(topic):
    return bool(WILDCARD_CHARS & set(topic)) or topic.startswith("$share/")


def audit(metadata, subscriptions):
    protected, allowed = topic_set(metadata, "protectedTopics"), topic_set(metadata, "allowedTopics")
    scopes = parse_scopes(metadata.get("subscriptionScopes", ""))
    restricted = bool(protected or allowed or scopes)
    rows = []
    for s in subscriptions:
        app, topic, sub_md = s["app"], s["topic"], s.get("metadata", {})
        if restricted and "topicsPattern" in sub_md:
            verdict = "refused: topicsPattern in subscription metadata"
        elif protected and is_wildcard(topic) and topic not in scopes.get(app, set()):
            verdict = "refused: wildcard on a component with protectedTopics"
        else:
            verdict = "unchanged"
        rows.append({"app": app, "topic": topic, "verdict": verdict})
    return rows


def delivery_allowed(app, protected, scopes, message_topic, subscribed_topic):
    """Third rule: a protected message reaching a different subscribed topic is dropped unless the app is scoped to it."""
    if message_topic in protected and message_topic != subscribed_topic:
        return message_topic in scopes.get(app, set())
    return True


def load_fixture():
    return json.loads((HERE / "fixture.json").read_text(encoding="utf-8"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("file", nargs="?", help="JSON with 'metadata' and 'subscriptions' (default: fixture.json)")
    ap.add_argument("--write", action="store_true", help="refresh expected.json from the fixture")
    a = ap.parse_args(argv)
    data = json.loads(Path(a.file).read_text(encoding="utf-8")) if a.file else load_fixture()
    rows = audit(data["metadata"], data["subscriptions"])
    if a.write and not a.file:
        (HERE / "expected.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8", newline="\n")
    for r in rows:
        print(f"{r['app']:10} {r['topic']:18} {r['verdict']}")
    return 1 if any(r["verdict"] != "unchanged" for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
