#!/bin/sh
# Throwaway test CA and a server certificate for other.test, valid two days. Author: Sandeep Belgavi.
# Keys are generated locally at run time and never committed.
set -e
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")"; mkdir -p pki; cd pki
openssl req -x509 -newkey rsa:2048 -nodes -keyout ca.key -out ca.pem -days 2 -subj "/CN=Probe Test CA" -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign" 2>/dev/null
openssl req -newkey rsa:2048 -nodes -keyout other.key -out other.csr -subj "/CN=other.test" 2>/dev/null
printf "subjectAltName=DNS:other.test\nbasicConstraints=CA:FALSE\n" > ext.cnf
openssl x509 -req -in other.csr -CA ca.pem -CAkey ca.key -CAcreateserial -out other.pem -days 2 -extfile ext.cnf 2>/dev/null
echo "pki ready"
