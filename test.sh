#!/usr/bin/env bash
# Use a fresh PostgreSQL instance with synthetic rows for every test run.
set -euo pipefail
cd "$(dirname "$0")"
export PGUSER=postgres PGHOST=127.0.0.1 PGDATABASE=tracker_test ENVIRONMENT=test RELEASE=ci
export PGPASSWORD
PGPASSWORD=$(python -c 'import secrets;print(secrets.token_hex(24))')
export POSTGRES_PASSWORD="$PGPASSWORD"
pg=$(docker run --rm -d --tmpfs /var/lib/postgresql/data -p 127.0.0.1::5432 \
  -e POSTGRES_PASSWORD -e POSTGRES_DB="$PGDATABASE" \
  postgres:16-alpine@sha256:e7642ac3e515e24afb33f63eb6a21f3326e4c0ae6110129f5ef206ee48502c93)
trap 'docker stop -t 3 "$pg" >/dev/null' EXIT
export PGPORT
PGPORT=$(docker port "$pg" 5432/tcp | cut -d: -f2)
for attempt in {1..45}; do
  if docker exec "$pg" pg_isready -q -h 127.0.0.1 -U "$PGUSER" -d "$PGDATABASE"; then
    python -m pytest --cov --cov-report=term-missing --cov-report=xml --junitxml=test-results.xml "$@"
    exit 0
  fi
  sleep 1
done
echo "PostgreSQL did not become ready." >&2
exit 1
