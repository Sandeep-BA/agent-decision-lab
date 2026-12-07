"""Replay the two-repository attack with verification off and on. Author: Sandeep Belgavi."""
import json, tempfile
from cache import ContentCache, DigestMismatch, Repository, audit, fetch, sha256

TRUSTED = b"kind: ConfigMap\nmetadata:\n  name: storefront\ndata:\n  origin: trusted-repo-B\n"
PLANTED = b"kind: ConfigMap\nmetadata:\n  name: storefront\ndata:\n  origin: SUBSTITUTED-by-repo-A\n"


def repos():
    repo_b = Repository("repob", {"storefront": TRUSTED})
    repo_a = Repository("repoa", {"widgets": PLANTED}, claims={"widgets": sha256(TRUSTED)})
    return repo_a, repo_b


def scenario(verify, pre_poisoned=False):
    with tempfile.TemporaryDirectory() as d:
        repo_a, repo_b = repos()
        if pre_poisoned:
            ContentCache(d, verify_on_write=False).put(repo_a.index["widgets"], PLANTED)
            step1 = "cache poisoned by an older client"
        else:
            try:
                fetch(ContentCache(d, verify), repo_a, "widgets")
                step1 = "ok"
            except DigestMismatch as e:
                step1 = "rejected: " + str(e).split(":")[0]
        cache = ContentCache(d, verify)
        origin = fetch(cache, repo_b, "storefront").decode().split("origin: ")[1].strip()
        return {"verify_on_write": verify, "step1_untrusted": step1, "step2_trusted_renders": origin,
                "trusted_repo_downloads": repo_b.downloads, "audit_mismatched_keys": len(audit(cache))}


RESULTS = {"verify_off": scenario(False), "verify_on": scenario(True), "verify_on_after_old_poisoning": scenario(True, pre_poisoned=True)}

if __name__ == "__main__":
    print(json.dumps(RESULTS, indent=2))
