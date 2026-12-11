#!/bin/sh
# Author: Sandeep Belgavi. Re-run the example and compare with the recorded output.
sh run.sh > build_output.txt 2>&1
if diff -u expected_output.txt build_output.txt; then echo "PASS"; else echo "FAIL"; exit 1; fi
