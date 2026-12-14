# download_path_symlink_check

**Author: Sandeep Belgavi**

Companion to the guide *Semantic Kernel Python 1.48.0: A Symlinked File Name Could Carry a Download Outside the Allowed Folder* on aicassindra.com
(https://aicassindra.com/blogs/security/semantic_kernel_1_48_download_path_symlink.html).

`download_path_check.py` implements two ways to check a local download path against allowed folders:

- `parent_only_check` resolves the folder part and joins the file name back on, unresolved. This is the shape `SessionsPythonTool._validate_local_path_for_download` had before Semantic Kernel Python 1.48.0.
- `full_path_check` resolves the whole path, file name included, and refuses a path that resolves to an allowed folder itself, as pull request 14791 does.

Both take a resolver, so the logic is tested with an in-memory table of links (`link_table_resolver`) that behaves the same on every operating system. `safe_open_for_write` is an extra hardening step for POSIX systems: it creates a new file with `O_EXCL | O_NOFOLLOW`. The code is an original implementation of the behaviour described in the pull request, not Semantic Kernel code.

Files: download_path_check.py, test_download_path_check.py, expected_output.json, requirements.txt, .env.example.

## Prerequisites

Python 3.11 or newer; recorded with Python 3.13.5 on Windows 11. Standard library only. Nothing is downloaded and no files outside a temporary folder are touched.

## Run

```
python download_path_check.py
python -m unittest -v
```

## Expected results

The demo uses the allowed folder `/srv/bookstore/downloads` with two planted links: `report.csv` points to `/etc/cron.d/report`, and `archive` points to another tenant's folder.

| Requested path | parent_only_check | full_path_check |
| --- | --- | --- |
| downloads/CASE-8812.csv | allow | allow |
| downloads/report.csv (file link) | allow, bytes go to /etc/cron.d/report | deny |
| downloads/archive/CASE-8812.csv (folder link) | deny | deny |
| downloads/../secrets.txt | deny | deny |
| downloads (the folder itself) | deny | deny |

`expected_output.json` holds the full rows.

## Tests

Eight tests: the recorded demo, that only the linked file name separates the two checks, where the parent-only check actually writes, prefix confusion (`downloads-old`), a link that stays inside the folder remaining allowed, a link loop, and two real file-system tests. The real-symlink test and the `O_NOFOLLOW` test run on Linux and macOS. On the recording machine (Windows without the symlink privilege) both were skipped, so the comparison there rests on the in-memory link table.

## Limitations

- The in-memory resolver applies `..` before following links, unlike a real `realpath`, which follows a link first. The demo avoids paths where the order matters.
- Resolving and then opening are separate steps. A process that can write into the folder can swap a link in between; `safe_open_for_write` narrows that on POSIX only, and Linux `openat2` with `RESOLVE_BENEATH` closes it fully.
- The Semantic Kernel download check is off unless `allowed_download_directories` is set; this example does not change that.
