# Math.abs(hashCode()) % n Can Be Negative: Bucket Java Keys With floorMod

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/java/java_hashcode_bucket_floormod_negative.html

`Buckets.java` prints the bucket each formula gives for four keys, three of which have `String.hashCode() == Integer.MIN_VALUE`. `buckets.py` is a faithful Python port of `String.hashCode` and of Java int remainder, with tests for every bucketing function and for the legacy-preserving fix.

## Prerequisites

JDK 15 or later for `Buckets.java` (it calls `Math.absExact`). Python 3.11 or later for the port and tests; standard library only.

## Commands

```text
java Buckets.java
python demo.py
python -m unittest discover -v
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

On JDK 23.0.2 (December 6, 2026, `recorded-java-output.txt`): CASE-1001 hashes to -854971171, giving 3 with `Math.abs(h) % 16` and 13 with `Math.floorMod`; the three MIN_VALUE strings give 0 with 16 buckets and -8 with `Math.abs(h) % 10`, where `floorMod` gives 2. The Python port reproduces these values.

## Limitations

String keys only. Other key types need their own hash definition; `hashCode` of many classes is not stable across processes.

Views are my own and do not represent any employer, past or present.
