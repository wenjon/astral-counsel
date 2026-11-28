#!/usr/bin/env bash
# Roll back the Astral Oracle deployment: stop the service and (optionally)
# deactivate the plugin. Keeps all data (sessions, notes) intact.
set -euo pipefail

HOST="${LPO_HOST:-ubuntu@144.24.21.154}"

echo "=== Stop and disable FastAPI service ==="
ssh "$HOST" "sudo systemctl stop astral-oracle.service 2>/dev/null || true; sudo systemctl disable astral-oracle.service 2>/dev/null || true"

echo "=== Verify port 8765 is free ==="
ssh "$HOST" "ss -ltnp | grep 8765 || echo 'port 8765 not listening'"

if [ "${DEACTIVATE_PLUGIN:-0}" = "1" ]; then
  echo "=== Deactivate WordPress plugin ==="
  ssh "$HOST" "wp plugin deactivate luckplusone-astral-oracle --path=/srv/www/luckplusone"
fi

echo "Rollback complete. Data preserved."
