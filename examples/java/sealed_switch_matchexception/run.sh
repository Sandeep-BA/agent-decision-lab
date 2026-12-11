#!/bin/sh
# Author: Sandeep Belgavi. Compile the app against version 1, run it against version 2.
set -e
rm -rf build && mkdir -p build
javac -d build/v1 v1/bookstore/ReturnReason.java enum1/bookstore/Channel.java
javac -d build/v2 v2/bookstore/ReturnReason.java enum2/bookstore/Channel.java
javac -cp build/v1 -d build/app app/app/RefundPolicy.java app/app/Route.java
javac --release 17 -cp build/v1 -d build/app17 app/app/Route.java
SEP=:; case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) SEP=';';; esac
echo "== sealed interface, app compiled by $(javac -version 2>&1)"; java -cp "build/v2${SEP}build/app" app.RefundPolicy
echo "== enum, default target";   java -cp "build/v2${SEP}build/app" app.Route
echo "== enum, --release 17";     java -cp "build/v2${SEP}build/app17" app.Route
echo "== recompiling the app against version 2:"; javac -cp build/v2 -d build/app2 app/app/RefundPolicy.java 2>&1 | head -1 || true
