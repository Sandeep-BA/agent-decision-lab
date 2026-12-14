# git_rename_detection

**Author: Sandeep Belgavi**

Companion to the guide *Git Does Not Record Renames: When log --follow, blame and Merges Lose a File* on aicassindra.com
(https://aicassindra.com/blogs/guides/git_rename_detection_follow_blame_merge.html).

Git stores snapshots. A rename is inferred whenever two trees are compared, by pairing a deleted path with an added path whose similarity reaches a threshold (50% by default). `rename_probe.py` builds throw-away repositories in a temporary folder and records:

1. move plus rewrite in one commit at growing edit sizes: the status Git reports, and whether `git log --follow` reaches the original commit, with the default threshold and with `-M30%`;
2. the same rewrite split into a rename-only commit and an edit commit;
3. `git blame` on functions moved into a new file, with and without `-C`;
4. an `ort` merge where one branch moves and edits the file and the other edits the old path;
5. the rename limit: `-l2` on a commit with four inexact renames, with new file names and with unchanged file names.

Synthetic files for Belgavi's Book Store. Commits use a fixed author and dates, and global and system Git configuration are ignored, so your settings do not change the result.

Files: rename_probe.py, test_rename_probe.py, recorded_run.json, requirements.txt, .env.example.

## Prerequisites

Python 3.11 or newer and Git on `PATH`. Recorded with Python 3.13.5 and Git 2.46.0 (Windows build) on Windows 11. Standard library only.

## Run

```
python rename_probe.py --out recorded_run.json
python -m unittest -v
```

The tests take about half a minute because each scenario creates real repositories.

## Expected results

| Lines rewritten of 20, in the move commit | Default | -M30% | log --follow reaches origin |
| --- | --- | --- | --- |
| 0, 4, 8, 10 | R100, R080, R060, R050 | same | yes |
| 12 | delete plus add | R040 | only with -M30% |
| 16 | delete plus add | delete plus add | no |

- Rename-only commit, then rewrite 16 lines: `log --follow` lists all three commits.
- `git blame refunds.py` after moving six helpers from `orders.py`: 0 of 13 lines on the original commit; with `-C`: 12 of 13.
- Merge after the move branch rewrote 4 lines: clean, and the fix lands in `policies/returns.py`. After 12 lines: `CONFLICT (modify/delete)`.
- Four moved files with new names: 4 renames by default, 0 with `-l2` and the warning "exhaustive rename detection was skipped due to too many files". With unchanged file names in a new folder: 4 renames even with `-l2`.

## Tests

Six tests: the 50% threshold and `-M30%`, the rename-only commit, blame with and without `-C`, the merge below and above the threshold, the rename limit, and a full fresh run compared with `recorded_run.json`.

## Limitations

- Similarity depends on file content and size; measure your own moves rather than relying on these cut-offs.
- The same-file-name behaviour under a tiny limit was observed with Git 2.46.0; other versions may differ.
- Recorded on one Git version and platform only.
