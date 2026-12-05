# Download Filenames From User Input: Build Content-Disposition Safely

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/security/content_disposition_download_filenames.html

A standard-library header builder that rejects control and format characters, removes path and Windows-reserved characters, keeps one extension, and always emits both `filename` and an RFC 8187 `filename*`. It ships with the Chrome and Python probes used in the article and their recorded output.

## Prerequisites

Python 3.11 or later; the builder and its tests use the standard library only (`requirements.txt` has no third-party packages). The optional browser probe needs Node.js 20 or later, Google Chrome installed at its default Windows path, and `playwright-core` 1.65.2 pinned in `probe/package.json`.

## Commands

```text
python demo.py
python -m unittest discover -v

# optional: re-run the probes
python probe/server_probe.py probe/chrome-results-2026-12-05.json
cd probe && npm install && node chrome_probe.cjs
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

Fixture names for case CASE-4107 are in `demo.py`. Expected: `Géetha return.pdf` gives `filename="G_etha return.pdf"; filename*=UTF-8''G%C3%A9etha%20return.pdf`; `invoice.pdf.exe` gives `invoice_pdf.exe`; `CON.txt` gives `_CON.txt`; any name with CR, LF, NUL, tab or a zero-width character raises `ValueError`. `probe/chrome-results-2026-12-05.json` records the suggested filenames from Chrome 158.0.8127.107 for eighteen headers, and `probe/server-results-2026-12-05.json` records Python 3.13.5 `http.server` writing an injected `Set-Cookie` line.

## Limitations

Chrome results describe one browser version on Windows 11 and are the suggested name only, before the operating system or download settings apply limits. The builder is a policy choice (collapse inner dots, 120-character cap), not a standard; adjust it and keep the tests. It does not inspect file contents.

Views are my own and do not represent any employer, past or present.
