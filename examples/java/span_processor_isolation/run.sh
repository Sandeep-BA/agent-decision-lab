#!/usr/bin/env bash
# Compile and run the probe against one SDK version. Usage: ./run.sh 1.69.0 end   (mode: start or end)
# Author: Sandeep Belgavi.
set -euo pipefail
cd "$(dirname "$0")"
v="${1:-1.69.0}"; mode="${2:-end}"
sep=":"; case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) sep=";";; esac
cp=$(ls lib$v/*.jar | tr '\n' "$sep")
mkdir -p "out$v"
javac -d "out$v" -cp "$cp" SpanProcessorProbe.java
java -cp "out$v$sep$cp" SpanProcessorProbe "$mode"
