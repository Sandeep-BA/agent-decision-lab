# Move OpenTofu Resources From count to for_each Without Recreating Them

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Move OpenTofu Resources From count to for_each Without Recreating Them* (https://aicassindra.com/blogs/cloud/opentofu_count_to_for_each_moved.html).

`example.py` downloads OpenTofu 1.13.11 from its GitHub release and verifies the archive against the SHA-256 published in `tofu_1.13.11_SHA256SUMS` (pinned in the source), or uses the binary named by `TOFU`. In a scratch directory it applies three warehouse shelves (`alpha`, `beta`, `gamma`) with the built-in `terraform_data` resource, whose `triggers_replace` stands in for arguments that force replacement, and then saves and inspects five plans: removing a middle item under `count`, switching to `for_each` with no `moved` blocks, with `beta` and `gamma` swapped by mistake, with the right mapping, and removing `beta` after applying the saved plan. `problems_in_plan` is the refactor gate from the article: it lists every change that is not a pure move or no-op.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5), standard library only. Network access to github.com for the one pinned download, or `TOFU` pointing at OpenTofu 1.13.11. Supported download platforms: Windows, Linux and macOS on amd64 or arm64 (Windows arm64 is not pinned). No cloud provider or credentials are used.

## Commands

From this directory:

```text
python example.py                       # download (once), run the five plans, compare with expected.json
python -m unittest -v test_example.py   # offline: gate tests and the recorded plans
RUN_TOFU=1 python -m unittest -v test_example.py   # also re-run the live probe
```

`python example.py` exits 0 when the live run matches `expected.json`; `--write` records a new run.

## Expected output

Recorded with OpenTofu v1.13.11 on Windows 11: removing `beta` under `count` replaces index 1 and destroys index 2; switching to `for_each` without `moved` blocks destroys three and creates three; the swapped mapping moves all three but still replaces `beta` and `gamma`, and the gate prints both with `delete+create`; the correct mapping gives three moves and an empty gate; after applying that saved plan, removing `beta` destroys only the `beta` key.

## Limitations

`terraform_data` has no remote object, so this shows plan addressing and replacement rules, not provider-specific update behaviour. One workspace and one ordering are modelled; workspaces whose lists differ need their own mappings. The downloaded binary is cached in `.tofu/` (ignored by Git). Views are my own and do not represent any employer, past or present.

## Configuration

`.env.example` lists the optional `TOFU` and `RUN_TOFU` settings. No secrets are needed.
