# tofu_module_source_reads

**Author: Sandeep Belgavi**

Companion to the guide *OpenTofu 1.13.12 Stops Remote Modules Reading Your Files During init* on aicassindra.com
(https://aicassindra.com/blogs/cloud/opentofu_1_13_12_module_source_file_reads.html).

`source_reads.py` builds a throwaway local Git repository that plays a remote module and runs `tofu init` against it with several versions. The module source expression tries to read a one-letter synthetic note outside the package; the only effect is which local subdirectory is selected.

Files: source_reads.py, test_source_reads.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, Git, and one or more OpenTofu binaries checked against their published SHA256SUMS. Recorded with 1.12.13, 1.12.14, 1.13.11 and 1.13.12 on Windows 11.

## Run

```
python source_reads.py ./tofu-1.13.11/tofu ./tofu-1.13.12/tofu
export TOFU_OLD=./tofu-1.13.11/tofu TOFU_NEW=./tofu-1.13.12/tofu
python -m unittest -v
```

## Expected output

```
OpenTofu v1.12.13
  fetched module, file inside the package   selected part a
  fetched module, file outside the package  selected part b
  fetched module, fileexists outside        selected part b
  fetched module, fileset inside            selected part a
  local path module, file outside           selected part b
OpenTofu v1.12.14
  fetched module, file inside the package   selected part a
  fetched module, file outside the package  refused: Invalid function argument
  fetched module, fileexists outside        refused: Error in function call
  fetched module, fileset inside            refused: Error in function call
  local path module, file outside           selected part b
OpenTofu v1.13.11
  fetched module, file inside the package   selected part a
  fetched module, file outside the package  selected part b
  fetched module, fileexists outside        selected part b
  fetched module, fileset inside            selected part a
  local path module, file outside           selected part b
OpenTofu v1.13.12
  fetched module, file inside the package   selected part a
  fetched module, file outside the package  refused: Invalid function argument
  fetched module, fileexists outside        refused: Error in function call
  fetched module, fileset inside            refused: Error in function call
  local path module, file outside           selected part b
```

## Tests

Two tests that need the binaries: the old version reads outside the package, and the new version refuses while a file inside the package still works.

## Limitations

- The repository is local and nothing is sent over a network.
- Only `file`, `fileexists` and `fileset` are exercised.
- Registry sources and provider installation are not covered.
