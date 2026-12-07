# Jetty 12.1.16 Ends zstd Frames Correctly When a Body Fills Whole 128 KiB Blocks

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/java/jetty_12_1_16_zstd_frame_end.html

The Java probe used for the Jetty 12.1.15 and 12.1.16 table, with a script that downloads the pinned jars from Maven Central and checks their SHA-1 files, and a Python toy block encoder that shows the finish-loop contract.

## Prerequisites

Python 3.11 or later for the toy model (standard library only). The Java probe needs a JDK 17 or newer, curl and network access to Maven Central.

## Commands

```text
python demo.py
cd java && sh run.sh 12.1.15
cd java && sh run.sh 12.1.16
python -m unittest discover -v
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

All data is synthetic (Belgavi's Book Store help-desk cases and services). Toy model: one end call followed by flush fails exactly at multiples of the block size; calling end until it reports completion passes for every length. `java/result-12.1.15.txt` and `java/result-12.1.16.txt` are the probe outputs on JDK 23 with zstd-jni 1.5.7-29: 12.1.15 fails at 131,072, 262,144 and 393,216 bytes; 12.1.16 decodes every size. `recorded-output.json` is the output of `python demo.py` on December 7, 2026.

## Limitations

The toy encoder is not zstd and makes no claim about zstd's buffering beyond the block-boundary contract. The Java results were recorded on one machine; rerun `run.sh` to check yours.

Views are my own and do not represent any employer, past or present.
