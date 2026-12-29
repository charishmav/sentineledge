
#!/bin/sh
# usage: certs.sh init [extra-server-IP] | certs.sh site NAME
set -eu

mkdir -p certs logs
cd certs

issue() {
  name="$1"
  extensions="$2"

  openssl req -newkey rsa:2048 -nodes \
    -keyout "$name.key" \
    -out "$name.csr" \
    -subj "/CN=$name"

  printf '%s\n' "$extensions" > "$name.ext"

  openssl x509 -req \
    -in "$name.csr" \
    -CA ca.crt \
    -CAkey ca.key \
    -CAcreateserial \
    -days 90 \
    -extfile "$name.ext" \
    -out "$name.crt"

  rm "$name.csr" "$name.ext"
}

case "$1" in
  init)
    openssl req -x509 -newkey rsa:4096 -nodes \
      -days 365 \
      -keyout ca.key \
      -out ca.crt \
      -subj "/CN=SentinelEdge CA" \
      -addext "basicConstraints=critical,CA:TRUE" \
      -addext "keyUsage=critical,keyCertSign,cRLSign" \
      -addext "subjectKeyIdentifier=hash"

    issue server "basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
subjectAltName=DNS:gateway,DNS:localhost${2:+,IP:$2}"
    ;;

  site)
    issue "$2" "basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=clientAuth"
    ;;

  *)
    echo "Usage: certs.sh init [extra-server-IP] | certs.sh site NAME"
    exit 1
    ;;
esac
