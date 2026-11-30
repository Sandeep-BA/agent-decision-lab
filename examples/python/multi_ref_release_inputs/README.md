# Per-Branch Ordering Is Enough for Agent Pushes: What Pando Drops and What Multi-Branch Jobs Must Record

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Per-Branch Ordering Is Enough for Agent Pushes: What Pando Drops and What Multi-Branch Jobs Must Record* (https://aicassindra.com/blogs/distributed/git_per_ref_consistency_multi_branch_jobs.html).

`release_inputs.sh` is the guide's release step: resolve each approved branch once with `git ls-remote`, record branch and commit, fetch the commits by id and merge them by id. The test builds a throwaway bare repository with two agent branches, runs the script, and then checks that a push landing on a branch after recording does not change the release.

## Prerequisites

git and bash on PATH (recorded with Git for Windows 2.46.0), CPython 3.11 or newer for the test.

## Commands

From this directory:

```text
python -m unittest -v test_example.py
bash release_inputs.sh   # in a clone with approved-branches.txt
```

## Expected output

Both tests pass: the recorded commits equal the branch tips, and a late commit is not merged.

## Limitations

Local file remotes only. Fetching by commit id needs a server that allows it, as the guide explains. The repository and branches are synthetic. All data is synthetic. Views are my own and do not represent any employer, past or present.
