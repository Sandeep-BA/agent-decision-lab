# layer_digest_eof

**Author: Sandeep Belgavi**

Companion to the guide *Flux 2.10.2: Verify OCI Layer Digests After Extraction, and Read the Stream to EOF* on aicassindra.com
(https://aicassindra.com/blogs/distributed/flux_2_10_2_oci_layer_digest_eof.html).

`digest_eof.py` builds a gzip tar layer with padding after the tar end marker, computes its digest while extracting, and compares stopping at the end marker with draining the stream to EOF, for a matching and a tampered layer.

Files: digest_eof.py, test_digest_eof.py, expected_output.json.

## Prerequisites

Python 3.11 or newer; tested with Python 3.13 on Windows. Standard library only.

## Run

```
python digest_eof.py
python -m unittest -v
```

## Expected results

Without draining, both layers are extracted after reading 135,168 of 1,058,924 bytes and nothing is verified; the tampered price file (045) is written. With draining, the tampered layer fails with a digest mismatch at EOF, but its file was already extracted.

## Tests

The tests check the recorded output, that a tampered layer extracts without the drain, that the drain detects tampering, that the files were already extracted, and that a matching layer verifies when drained.

## Limitations

- Python's gzip reader buffers differently from Go; the byte counts are this example's, not source-controller's.
- Extract into a temporary directory and move it only after verification; the example shows why.
