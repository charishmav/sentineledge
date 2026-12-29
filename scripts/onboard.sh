#!/bin/sh
# Issue (or renew) a site certificate and register the site. usage: onboard.sh NAME
set -eu
echo "$1" | grep -Eq '^[a-z0-9-]{1,30}$' || { echo "invalid name"; exit 1; }
case "$1" in ca|server) echo "reserved name"; exit 1;; esac
sh scripts/certs.sh site "$1"
docker compose exec -T db psql -v ON_ERROR_STOP=1 -U sentinel -c \
  "INSERT INTO sites(name) VALUES('$1') ON CONFLICT (name) DO UPDATE SET active=true"
docker compose restart "$1" 2>/dev/null || true
