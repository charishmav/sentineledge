
#!/bin/sh
set -eu

# Create required directories
mkdir -p logs/site-a logs/site-b
touch logs/site-a/site-a.log logs/site-b/site-b.log

# Generate missing environment secrets without overwriting existing ones
umask 077
touch .env

grep -q '^DB_PASSWORD=' .env || \
  printf 'DB_PASSWORD=%s\n' "$(openssl rand -hex 16)" >> .env

grep -q '^GATEWAY_KEY=' .env || \
  printf 'GATEWAY_KEY=%s\n' "$(openssl rand -hex 32)" >> .env

chmod 600 .env

# Generate the CA and gateway certificate if missing
if [ ! -f certs/ca.crt ] || \
   [ ! -f certs/ca.key ] || \
   [ ! -f certs/server.crt ] || \
   [ ! -f certs/server.key ]; then
  sh scripts/certs.sh init
fi

# Start infrastructure
docker compose up --build -d --wait \
  db redis api worker gateway prometheus grafana

# Issue and register site certificates
sh scripts/onboard.sh site-a
sh scripts/onboard.sh site-b

# Start agents
docker compose --profile agents up --build -d site-a site-b
