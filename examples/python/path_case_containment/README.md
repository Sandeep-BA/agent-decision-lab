# When C: and c: Disagree: Path Containment Checks on Case-Insensitive File Systems Must Fail Closed

Author: **Sandeep Belgavi**.

Original teaching example, companion to *When C: and c: Disagree: Path Containment Checks on Case-Insensitive File Systems Must Fail Closed* (https://aicassindra.com/blogs/security/windows_path_case_containment_fail_closed.html).

`containment.py` uses `ntpath` (Windows path rules on any operating system) to compare four containment checks (case-sensitive, lower-cased, `PureWindowsPath.is_relative_to`, and a prefix test without a separator) and two ignore filters built on them: fail-open, where "not inside" means "no rule matched", and fail-closed, where it means "refuse". It follows the shape described in gemini-cli pull request 29999, released in v0.68.0 on 10 November 2026.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install. The results are the same on every operating system.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: with the root `C:\Users\Geetha\shop` and editor-cased paths, the case-sensitive check puts every path outside, so the fail-open filter processes `.env` and `secrets\api.txt` despite the ignore rules, while the fail-closed filter refuses them; lower-casing and `PureWindowsPath` place them inside and skip them as ignored; the prefix test without a separator wrongly accepts `shop-old`; `..` segments are normalised before every check.

## Limitations

Lexical checks only: no links, per-directory case sensitivity or real file system lookups. The ignore matcher is a small subset of gitignore semantics. The Gemini CLI bug itself was not reproduced. All data is synthetic. Views are my own and do not represent any employer, past or present.
