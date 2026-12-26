# cargo_trim_paths

**Author: Sandeep Belgavi**

Companion to the guide *Cargo trim-paths in Rust 1.101: Keep Build Paths Out of Release Binaries* on aicassindra.com
(https://aicassindra.com/blogs/security/rust_1_101_cargo_trim_paths.html).

`app/` is a small Rust program with one dependency and three release profiles: no trimming, `trim-paths = "object"` and `trim-paths = "all"`. `inspect_paths.py` counts occurrences of a directory in a binary and shows where two builds differ. `measured_paths.txt` is the recorded result.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: app/, inspect_paths.py, measured_paths.txt, test_inspect_paths.py, requirements.txt, .env.example.

## Prerequisites

Rust and Cargo 1.101.0 or newer; Python 3.10 or newer, standard library only, for the inspector.

## Run

```
cd app
cargo build --locked --release
cargo build --locked --profile trimmed
cd ..
python inspect_paths.py scan app/target/release/case-lookup "$HOME"
python inspect_paths.py scan app/target/trimmed/case-lookup "$HOME"
python -m unittest -v
```

## Expected output

The first scan prints the occurrences and exits 1; the second prints `0 occurrences` and exits 0. On Windows the file ends in `.exe`. Recorded counts are in `measured_paths.txt`.

## Tests

Four tests of the inspector on synthetic bytes: both slash styles, UTF-16 text, clean data, and naming the PE header fields that differ.

## Limitations

- Measured on x86_64-pc-windows-gnu only. Separate debug files (PDB, dSYM, dwp) were not inspected.
- The scanner finds plain text. Compressed or encrypted sections hide paths from it.
- Identical bytes were checked for two directories on one machine with one toolchain, not across machines.
