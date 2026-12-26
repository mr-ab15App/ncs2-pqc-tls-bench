#!/bin/bash
# Generates test-only certificate chains: root -> intermediate -> leaf.
# Per NCS-2:2026 control 5-1-3-1, post-quantum root CAs use an ADVANCED-level
# algorithm, so every ML-DSA chain is rooted in ML-DSA-87.
set -e
cd "$(dirname "$0")"
O="${OPENSSL:-openssl}"
EXT='[ca]
basicConstraints=critical,CA:TRUE
keyUsage=critical,keyCertSign,cRLSign
subjectKeyIdentifier=hash
[leaf]
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature
extendedKeyUsage=serverAuth
subjectAltName=DNS:server.test
subjectKeyIdentifier=hash
authorityKeyIdentifier=keyid'
root() { # dir keyargs md
  mkdir -p $1; echo "$EXT" > $1/ext.cnf
  $O genpkey $2 -out $1/root.key
  $O req -new -x509 -key $1/root.key $3 -days 3650 -subj "/CN=Test Root $1" -extensions ca \
     -config <(printf "[req]\ndistinguished_name=d\n[d]\n"; echo "$EXT") -out $1/root.crt
}
chain() { # dir rootdir keyargs md
  mkdir -p $1; echo "$EXT" > $1/ext.cnf
  [ "$1" != "$2" ] && cp $2/root.key $2/root.crt $1/
  $O genpkey $3 -out $1/int.key; $O genpkey $3 -out $1/leaf.key
  $O req -new -key $1/int.key $4 -subj "/CN=Test Intermediate $1" -out $1/int.csr
  $O x509 -req -in $1/int.csr -CA $1/root.crt -CAkey $1/root.key $4 -days 1825 -extfile $1/ext.cnf -extensions ca -set_serial 2 -out $1/int.crt
  $O req -new -key $1/leaf.key $4 -subj "/CN=server.test" -out $1/leaf.csr
  $O x509 -req -in $1/leaf.csr -CA $1/int.crt -CAkey $1/int.key $4 -days 365 -extfile $1/ext.cnf -extensions leaf -set_serial 3 -out $1/leaf.crt
  cat $1/leaf.crt $1/int.crt > $1/chain.pem
  $O verify -CAfile $1/root.crt -untrusted $1/int.crt $1/leaf.crt
}
root ecp256 "-algorithm EC -pkeyopt ec_paramgen_curve:P-256" -sha256; chain ecp256 ecp256 "-algorithm EC -pkeyopt ec_paramgen_curve:P-256" -sha256
root ecp384 "-algorithm EC -pkeyopt ec_paramgen_curve:P-384" -sha384; chain ecp384 ecp384 "-algorithm EC -pkeyopt ec_paramgen_curve:P-384" -sha384
root mldsa87 "-algorithm ML-DSA-87" ""; chain mldsa87 mldsa87 "-algorithm ML-DSA-87" ""
chain mldsa65r87 mldsa87 "-algorithm ML-DSA-65" ""
chain mldsa44r87 mldsa87 "-algorithm ML-DSA-44" ""
