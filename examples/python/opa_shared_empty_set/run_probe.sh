#!/bin/sh
# Reproduce GHSA-3286-9922-cjp3 on one OPA server process, on 1.23.1 and on 1.23.2. Author: Sandeep Belgavi.
# Downloads the official release binary and checks its published SHA-256 before running it.
# OPA_OS/OPA_ARCH default to the Windows build used for the recorded output; set them for your platform,
# for example OPA_OS=linux OPA_ARCH=amd64 (asset name opa_linux_amd64) or OPA_OS=darwin OPA_ARCH=arm64.
set -u
cd "$(dirname "$0")"
POLICY_DIR=${POLICY_DIR:-policies}   # POLICY_DIR=policies_rewritten runs the rewrite
OPA_OS=${OPA_OS:-windows}; OPA_ARCH=${OPA_ARCH:-amd64}; EXT=""; [ "$OPA_OS" = windows ] && EXT=.exe
for v in 1.23.1 1.23.2; do
  asset=opa_${OPA_OS}_${OPA_ARCH}${EXT}
  [ -f opa_$v$EXT ] || curl -sSL -o opa_$v$EXT "https://github.com/open-policy-agent/opa/releases/download/v$v/$asset"
  want=$(curl -sSL "https://github.com/open-policy-agent/opa/releases/download/v$v/$asset.sha256" | cut -d' ' -f1)
  got=$(sha256sum opa_$v$EXT | cut -d' ' -f1)
  [ "$want" = "$got" ] || { echo "checksum mismatch for $v"; exit 2; }
  chmod +x opa_$v$EXT
  ./opa_$v$EXT run --server --addr 127.0.0.1:18181 --log-level error "$POLICY_DIR/orders.rego" policies/refunds.rego data.json >/dev/null 2>&1 &
  PID=$!; sleep 3
  q() { curl -s -X POST "http://127.0.0.1:18181/v1/data/$1" -H 'Content-Type: application/json' -d "$2"; echo; }
  echo "== OPA $v"
  echo -n "1 refunds.allow for roles [viewer]: "; q refunds/allow '{"input":{"roles":["viewer"]}}'
  echo -n "2 orders.roles with breakglass=false: "; q orders/roles '{"input":{"breakglass":false}}'
  echo -n "3 refunds.allow for roles [viewer]: "; q refunds/allow '{"input":{"roles":["viewer"]}}'
  echo -n "4 orders.roles with breakglass=true: "; q orders/roles '{"input":{"breakglass":true}}'
  echo -n "5 refunds.allow for roles [viewer]: "; q refunds/allow '{"input":{"roles":["viewer"]}}'
  echo -n "6 refunds.privileged for roles [viewer]: "; q refunds/privileged '{"input":{"roles":["viewer"]}}'
  kill $PID; sleep 1
done
