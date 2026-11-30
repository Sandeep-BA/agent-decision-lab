"""One contract suite for a fake and for the real service, so agent workflow tests stay honest.

Author: Sandeep Belgavi. Companion to
https://aicassindra.com/blogs/system_design/agent_workflow_verified_service_fakes.html

Belgavi's Book Store returns API, simulated in-process:
  Sandbox(version=1)  stands in for the real service's sandbox (the thing you cannot run in unit tests)
  Sandbox(version=2)  the same service after a change: a reason code becomes required
  VerifiedFake        an in-memory implementation maintained by the service team
  HandMock            the usual mock: returns 201 for anything
CONTRACTS run against any of them. agent_refund_workflow is the deterministic part of an agent's refund
flow (the tool calls it makes for a planned action) and is tested against the fake.
"""
import json
import sys


class Sandbox:
    """Rules the real service enforces. version 2 adds a required reason code."""

    def __init__(self, version=1, rate_limit=5):
        self.version, self.rate_limit = version, rate_limit
        self.returns, self.keys, self.calls = {}, {}, 0

    def handle(self, method, path, headers=None, body=None):
        headers, body = headers or {}, body or {}
        self.calls += 1
        if self.calls > self.rate_limit:
            return 429, {"Retry-After": "2"}, {"error": "rate_limited"}
        if method == "POST" and path == "/returns":
            key = headers.get("Idempotency-Key")
            if not key:
                return 400, {}, {"error": "idempotency_key_required"}
            if key in self.keys:
                prior_body, prior_resp = self.keys[key]
                if prior_body != body:
                    return 409, {}, {"error": "idempotency_key_reused_with_different_body"}
                return prior_resp
            isbn = str(body.get("isbn", ""))
            if len(isbn) != 13 or not isbn.isdigit():
                return 422, {}, {"error": "invalid_isbn"}
            if body.get("days_since_delivery", 0) > 30 and not body.get("damaged"):
                return 422, {}, {"error": "outside_return_window"}
            if self.version >= 2 and body.get("reason") not in ("damaged", "wrong_title", "changed_mind"):
                return 422, {}, {"error": "reason_required"}
            rid = f"RET-{len(self.returns) + 1:04d}"
            self.returns[rid] = dict(body, status="open")
            resp = (201, {}, {"return_id": rid, "status": "open"})
            self.keys[key] = (dict(body), resp)
            return resp
        if method == "GET" and path.startswith("/returns/"):
            rid = path.rsplit("/", 1)[1]
            if rid not in self.returns:
                return 404, {}, {"error": "not_found"}
            return 200, {}, {"return_id": rid, "status": self.returns[rid]["status"]}
        return 404, {}, {"error": "no_route"}


class VerifiedFake(Sandbox):
    """The fake is a deliberately small reimplementation of version 1 without persistence or networking.
    It is 'verified' only while CONTRACTS pass against both it and the current sandbox."""

    def __init__(self):
        super().__init__(version=1, rate_limit=5)


class HandMock:
    def handle(self, method, path, headers=None, body=None):
        return 201, {}, {"return_id": "RET-0001", "status": "open"}


R = {"isbn": "9780000000011", "days_since_delivery": 10, "damaged": False, "reason": "changed_mind"}
CONTRACTS = [
    ("creates a return", [("POST", "/returns", {"Idempotency-Key": "k1"}, R)], [201]),
    ("requires an idempotency key", [("POST", "/returns", {}, R)], [400]),
    ("replays the same key and body", [("POST", "/returns", {"Idempotency-Key": "k1"}, R)] * 2, [201, 201]),
    ("rejects a reused key with a different body",
     [("POST", "/returns", {"Idempotency-Key": "k1"}, R), ("POST", "/returns", {"Idempotency-Key": "k1"}, dict(R, isbn="9780000000028"))], [201, 409]),
    ("rejects an invalid ISBN", [("POST", "/returns", {"Idempotency-Key": "k2"}, dict(R, isbn="97800"))], [422]),
    ("enforces the 30-day window", [("POST", "/returns", {"Idempotency-Key": "k3"}, dict(R, days_since_delivery=45))], [422]),
    ("allows late returns of damaged books", [("POST", "/returns", {"Idempotency-Key": "k4"}, dict(R, days_since_delivery=45, damaged=True, reason="damaged"))], [201]),
    ("returns 404 for an unknown return", [("GET", "/returns/RET-9999", {}, None)], [404]),
    ("rate limits the sixth call", [("GET", "/returns/RET-9999", {}, None)] * 6, [404] * 5 + [429]),
    ("accepts a request without a reason code", [("POST", "/returns", {"Idempotency-Key": "k5"}, {k: v for k, v in R.items() if k != "reason"})], [201]),
]


def run_contracts(make):
    results = {}
    for name, steps, want in CONTRACTS:
        svc = make()
        got = [svc.handle(*s)[0] for s in steps]
        results[name] = "pass" if got == want else f"fail (got {got})"
    return results


def agent_refund_workflow(svc, plan):
    """Deterministic tool-call layer under an agent. The agent proposes plan steps; this code executes them.
    Bug on purpose in the 'naive' variant: a retry after a timeout builds a fresh body with the corrected ISBN
    but reuses the idempotency key."""
    out = []
    for step in plan:
        status, headers, body = svc.handle("POST", "/returns", {"Idempotency-Key": step["key"]}, step["body"])
        if status == 429:
            out.append(("backoff", headers.get("Retry-After")))
            continue
        out.append((status, body.get("return_id") or body.get("error")))
    return out


PLAN = [{"key": "case-4102-return", "body": dict(R, isbn="9780000000011")},
        {"key": "case-4102-return", "body": dict(R, isbn="9780000000028")}]


def main():
    matrix = {
        "hand_mock": run_contracts(HandMock),
        "verified_fake": run_contracts(VerifiedFake),
        "sandbox_v1": run_contracts(lambda: Sandbox(1)),
        "sandbox_v2": run_contracts(lambda: Sandbox(2)),
    }
    summary = {k: sum(v == "pass" for v in r.values()) for k, r in matrix.items()}
    workflow = {"hand_mock": agent_refund_workflow(HandMock(), PLAN), "verified_fake": agent_refund_workflow(VerifiedFake(), PLAN)}
    drift = [n for n in matrix["verified_fake"] if matrix["verified_fake"][n] != matrix["sandbox_v2"][n]]
    json.dump({"contracts_passed_of": len(CONTRACTS), "passed": summary, "matrix": matrix,
               "workflow_with_reused_key": workflow, "fake_drift_against_sandbox_v2": drift}, sys.stdout, indent=2, default=list)
    print()


if __name__ == "__main__":
    main()
