"""Author: Sandeep Belgavi.

Move OpenTofu resources from count to for_each without recreating them. Downloads OpenTofu
1.13.11 from its GitHub release with a pinned SHA-256 (or uses $TOFU), then runs five plans in a
scratch directory with the built-in terraform_data resource, so no cloud provider or credentials
are involved. Each plan is saved, read back with `tofu show -json`, summarised and passed through
a refactor gate that fails on anything other than a pure move or no-op.
"""
import hashlib
import io
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).parent
VERSION = "1.13.11"
# From tofu_1.13.11_SHA256SUMS on the v1.13.11 release.
SHA256 = {
    "windows_amd64": "69c12bbd6b32a1f65bf7450a81085beae105ba40a06fc9d71f3009eac91182f0",
    "linux_amd64": "3bbd03884e96daa05e11c94ae3d785ba4506d945993c636868eb9b847e3298ba",
    "linux_arm64": "9ac9aba534832edfa9d667a818841374ec04c3355dd22d746fc3ca66a50f4c6a",
    "darwin_amd64": "52cb9745f7d2c0c60429afa2f775c5462345baed6888168c1df42b8ac32d873e",
    "darwin_arm64": "4566b9368d342ea4761705f2b617a05af78fac37970aa9e7b572bd5027c50449",
}
SHELVES = ["alpha", "beta", "gamma"]
VAR = 'variable "shelves" {\n  type = list(string)\n}\n'
COUNT = '''resource "terraform_data" "shelf" {
  count            = length(var.shelves)
  input            = var.shelves[count.index]
  triggers_replace = var.shelves[count.index]
}
'''
EACH = '''resource "terraform_data" "shelf" {
  for_each         = toset(var.shelves)
  input            = each.key
  triggers_replace = each.key
}
'''


def moved_blocks(keys):
    return "".join(f'moved {{\n  from = terraform_data.shelf[{i}]\n  to   = terraform_data.shelf["{k}"]\n}}\n'
                   for i, k in enumerate(keys))


def problems_in_plan(plan):
    """Every resource change in `tofu show -json` output that is not a pure move or no-op."""
    return [f"{c['address']}: {'+'.join(c['change']['actions'])}"
            for c in plan.get("resource_changes", []) if c["change"]["actions"] != ["no-op"]]


def summarise(plan):
    rows = [c for c in plan.get("resource_changes", [])
            if c["change"]["actions"] != ["no-op"] or c.get("previous_address")]
    return {"create": sum("create" in c["change"]["actions"] for c in rows),
            "delete": sum("delete" in c["change"]["actions"] for c in rows),
            "moved": sum(bool(c.get("previous_address")) for c in rows),
            "changes": sorted(f"{c['address']} {'+'.join(c['change']['actions'])}"
                              + (f" from {c['previous_address']}" if c.get("previous_address") else "") for c in rows)}


def platform_key():
    osname = {"Windows": "windows", "Linux": "linux", "Darwin": "darwin"}[platform.system()]
    arch = {"amd64": "amd64", "x86_64": "amd64", "arm64": "arm64", "aarch64": "arm64"}[platform.machine().lower()]
    return f"{osname}_{arch}"


def ensure_tofu():
    if os.environ.get("TOFU"):
        return os.environ["TOFU"]
    key = platform_key()
    dest = HERE / ".tofu" / VERSION
    exe = dest / ("tofu.exe" if key.startswith("windows") else "tofu")
    if not exe.exists():
        url = f"https://github.com/opentofu/opentofu/releases/download/v{VERSION}/tofu_{VERSION}_{key}.zip"
        data = urllib.request.urlopen(url, timeout=120).read()
        digest = hashlib.sha256(data).hexdigest()
        if digest != SHA256[key]:
            raise SystemExit(f"checksum mismatch for {url}: {digest}")
        dest.mkdir(parents=True, exist_ok=True)
        zipfile.ZipFile(io.BytesIO(data)).extractall(dest)
        exe.chmod(0o755)
    return str(exe)


class Workdir:
    def __init__(self, tofu):
        self.tofu, self.dir = tofu, Path(tempfile.mkdtemp(prefix="tofu-shelves-"))
        self.env = {**os.environ, "TF_IN_AUTOMATION": "1", "CHECKPOINT_DISABLE": "1"}

    def run(self, *args):
        r = subprocess.run([self.tofu, *args], cwd=self.dir, capture_output=True, text=True, env=self.env)
        if r.returncode != 0:
            raise RuntimeError(r.stdout + r.stderr)
        return r.stdout

    def write(self, body, shelves, moved=""):
        (self.dir / "main.tf").write_text(VAR + body, encoding="utf-8")
        (self.dir / "terraform.tfvars.json").write_text(json.dumps({"shelves": shelves}), encoding="utf-8")
        (self.dir / "moved.tf").write_text(moved, encoding="utf-8")

    def plan(self):
        self.run("plan", "-no-color", "-out=plan.bin")
        return json.loads(self.run("show", "-json", "plan.bin"))


def run_steps(tofu):
    w = Workdir(tofu)
    try:
        version = w.run("version").splitlines()[0]
        w.write(COUNT, SHELVES)
        w.run("init", "-no-color")
        w.run("apply", "-auto-approve", "-no-color")
        steps = []

        def step(name, plan):
            steps.append({"step": name, **summarise(plan), "gate": problems_in_plan(plan)})

        w.write(COUNT, ["alpha", "gamma"])
        step("count: remove beta from the middle of the list", w.plan())
        w.write(EACH, SHELVES)
        step("for_each without moved blocks", w.plan())
        w.write(EACH, SHELVES, moved_blocks(["alpha", "gamma", "beta"]))
        step("for_each with moved blocks, beta and gamma swapped", w.plan())
        w.write(EACH, SHELVES, moved_blocks(SHELVES))
        step("for_each with moved blocks in the right order", w.plan())
        w.run("apply", "-auto-approve", "-no-color", "plan.bin")  # apply the saved, gated plan
        w.write(EACH, ["alpha", "gamma"], moved_blocks(SHELVES))
        step("after that apply, remove beta", w.plan())
        return {"tofu": version, "steps": steps}
    finally:
        shutil.rmtree(w.dir, ignore_errors=True)


def main():
    out = run_steps(ensure_tofu())
    expected = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))
    print(json.dumps(out, indent=2))
    if "--write" in sys.argv:
        (HERE / "expected.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
        return 0
    ok = out == expected
    print("matches expected.json" if ok else "DIFFERS from expected.json")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
