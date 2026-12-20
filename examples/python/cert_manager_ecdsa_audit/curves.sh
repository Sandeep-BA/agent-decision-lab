#!/usr/bin/env bash
# P-256 against P-384 with the local OpenSSL: request size, signature size, operations per second. Author: Sandeep Belgavi.
# usage: bash curves.sh    Works in a temporary directory that it removes.
set -eu
export MSYS_NO_PATHCONV=1
dir=$(mktemp -d); trap 'rm -rf "$dir"' EXIT; cd "$dir"
openssl version
printf 'case text' > msg
for c in P-256:sha256 P-384:sha384; do
  curve=${c%:*} md=${c#*:}
  openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:$curve -out key.pem 2>/dev/null
  openssl req -new -key key.pem -subj /CN=storefront.bookstore.example -$md -outform DER -out req.der
  openssl req -x509 -key key.pem -subj /CN=storefront.bookstore.example -$md -days 90 -addext 'keyUsage=critical,digitalSignature' -outform DER -out cert.der
  openssl dgst -$md -sign key.pem -out sig msg
  echo "$curve  request $(wc -c < req.der) bytes  self-signed certificate $(wc -c < cert.der) bytes  signature $(wc -c < sig) bytes"
done
openssl speed -seconds 3 ecdsap256 ecdsap384 2>/dev/null | grep -E 'sign|ecdsa'
