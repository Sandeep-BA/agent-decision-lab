# tokio_stdout_shutdown

**Author: Sandeep Belgavi**

Companion to the guide *Tokio 1.55: shutdown on stdout Now Waits, and full Drops parking_lot* on aicassindra.com
(https://aicassindra.com/blogs/threading/tokio_1_55_parking_lot_stdout_shutdown.html).

`app/` writes about one megabyte to Tokio's standard output and ends in one of five ways. `run_modes.py` starts it with a reader that waits 1.5 seconds and with a closed pipe, and counts the bytes that arrive.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: app/, run_modes.py, measured_1.54.2.json, measured_1.55.0.json, test_measured.py, requirements.txt, .env.example.

## Prerequisites

Rust 1.85 or newer (recorded with 1.101.0) and Python 3.10 or newer, standard library only, for the runner.

## Run

```
cd app
cargo build --locked
cd ..
python run_modes.py app/target/debug/stdout-shutdown 10
python -m unittest -v
```

## Expected output

`measured_1.55.0.json`: `shutdown` before exit delivers 1,040,000 bytes in 10 of 10 runs. In `measured_1.54.2.json` it delivers none and still reports ok. To repeat the old run, set the version in app/Cargo.toml to `=1.54.2` and build without `--locked`.

## Tests

Three tests read the recorded runs: shutdown before exit, the unchanged modes, and the closed pipe.

## Limitations

- Ten runs per mode on x86_64-pc-windows-gnu with a debug build.
- Pipe sizes differ between systems; the output must be larger than the pipe for a stable result.
- Child process input on Windows uses the same code and was not tested.
