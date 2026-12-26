#!/usr/bin/env bash
set -euo pipefail
export POSTGRES_PASSWORD="$(python -c 'import secrets; print(secrets.token_hex(32))')"
export GATEWAY_API_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
trap 'docker compose logs --tail=80; docker compose down -v' EXIT
docker compose config --quiet
docker compose up --build -d --wait --wait-timeout 180
curl --fail --silent http://127.0.0.1:8000/health
curl --fail --silent http://127.0.0.1:8080/ >/dev/null
url=http://127.0.0.1:8080/api/v1/monitoring/usage
test "$(curl -s -o /dev/null -w '%{http_code}' "$url")" = 401
curl --fail --silent -H "X-API-Key: $GATEWAY_API_KEY" "$url" >/dev/null

docker compose exec -T gateway python -m backend.scripts.seed_demo
docker compose exec -T gateway python -m backend.scripts.seed_demo
docker compose exec -T gateway python -m pip check
# Run the examples in the gateway container; loopback points to the gateway.
docker compose cp examples/quickstart.py gateway:/tmp/quickstart.py
docker compose cp examples/async_quickstart.py gateway:/tmp/async_quickstart.py
docker compose exec -T -e PYTHONPATH=/app gateway python /tmp/quickstart.py
docker compose exec -T -e PYTHONPATH=/app gateway python /tmp/async_quickstart.py
