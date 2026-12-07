#!/bin/sh
# Download the pinned jars from Maven Central, check their SHA-1 files, compile and run the probe.
# Author: Sandeep Belgavi. Usage: sh run.sh 12.1.15   or   sh run.sh 12.1.16   (JDK 17 or newer)
set -eu
JETTY="${1:?jetty version, for example 12.1.16}"
ZSTD=1.5.7-29
SLF4J=2.0.17
M=https://repo1.maven.org/maven2
DIR="lib-$JETTY"
mkdir -p "$DIR"
fetch() { # group-path artifact version
  jar="$DIR/$2.jar"
  curl -fsSL "$M/$1/$2/$3/$2-$3.jar" -o "$jar"
  want=$(curl -fsSL "$M/$1/$2/$3/$2-$3.jar.sha1" | cut -c1-40)
  got=$(sha1sum "$jar" | cut -c1-40)
  [ "$want" = "$got" ] || { echo "SHA-1 mismatch for $jar" >&2; exit 1; }
}
for a in jetty-util jetty-io jetty-http; do fetch org/eclipse/jetty "$a" "$JETTY"; done
for a in jetty-compression-common jetty-compression-zstandard; do fetch org/eclipse/jetty/compression "$a" "$JETTY"; done
fetch com/github/luben zstd-jni "$ZSTD"
fetch org/slf4j slf4j-api "$SLF4J"
SEP=":"; case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) SEP=";";; esac
CP=$(ls "$DIR"/*.jar | tr '\n' "$SEP")
javac -cp "$CP" -d "out-$JETTY" ZstdEndProbe.java
java --enable-native-access=ALL-UNNAMED -cp "$CP$SEP""out-$JETTY" ZstdEndProbe
