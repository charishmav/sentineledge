# SentinelEdge

A multi-site security event monitoring platform with mutual TLS (mTLS), event detection, tenant isolation, asynchronous processing, and monitoring dashboards.

## Architecture

```text
Site Agents
    |
    v
Nginx Gateway (mTLS)
    |
    v
FastAPI
    |
    v
Redis Queue
    |
    v
Background Worker
    |
    v
PostgreSQL
```

## Detection capabilities

- Brute-force login detection
- Port-scan detection
- Isolation Forest anomaly detection (requires sufficient historical data)

## Prerequisites

- Docker Desktop (macOS) or Docker Engine with Docker Compose
- Python 3.12+ for local tests
- OpenSSL

## Quick start

```bash
git clone https://github.com/charishmav/sentineledge.git
cd sentineledge
sh scripts/start.sh
```

The startup script creates missing local secrets, initializes certificates when needed, starts infrastructure, registers Site A and Site B, and starts both agents.

Run end-to-end tests:

```bash
pip install requests
python3 tests/e2e.py
```

Run unit tests:

```bash
pip install pytest
python3 -m pytest -q tests/test_detect.py
```

## Dashboard

Grafana: http://localhost:3001

Change the default Grafana admin password after your first login.

## Anomaly demonstration

```bash
python3 scripts/simulate.py logs/site-a/site-a.log --baseline
```

The baseline generates approximately 40 minutes of historical events.

## Operations

Renew or issue a site's certificate and register it:

```bash
sh scripts/onboard.sh site-a
```

Disable a site:

```bash
docker compose exec db psql -U sentinel -c \
"UPDATE sites SET active=false WHERE name='site-a';"
```

## Security notes

- Site agents authenticate to the gateway using client certificates.
- The gateway validates client certificates and forwards site identity to the API.
- The API rejects requests that bypass gateway authentication.
- Local secrets and certificates are excluded from version control.
- Locally generated certificates are for development and demonstration. Production deployments require appropriate certificate lifecycle and secrets management.

## Failure testing

Test recovery by stopping and restarting individual SentinelEdge services, such as the worker, Redis, database, or gateway. Record the impact and recovery time.

## Planned improvements

- Kubernetes/k3s deployment
- Keycloak-based identity and access management
- WireGuard and separate site machines
- Terraform and Ansible
- Argo CD deployment workflows
- Image signing
- Loki log aggregation
- Operational alert notifications
- Performance and load benchmarks

## License

Add a license before distributing or accepting external contributions.