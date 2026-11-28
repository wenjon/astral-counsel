#!/usr/bin/env bash
# Deploy the Astral Oracle FastAPI service to the Oracle host.
# Run from the repository root. Idempotent; safe to re-run.
set -euo pipefail

HOST="${LPO_HOST:-ubuntu@144.24.21.154}"
REMOTE_DIR=/home/ubuntu/services/astral-oracle

echo "=== 1. Configure protected secrets (needs sudo on host) ==="
echo "    Run configure-secrets.sh on the host first if not already done."

echo "=== 2. Sync service source ==="
rsync -az --exclude '.venv' --exclude '__pycache__' --exclude '.pytest_cache' \
  services/astral-oracle/ "$HOST:$REMOTE_DIR/"

echo "=== 3. Create venv and install ==="
ssh "$HOST" bash -s <<'REMOTE'
set -e
cd /home/ubuntu/services/astral-oracle
if [ ! -x .venv/bin/python ]; then python3 -m venv .venv; fi
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -e .
REMOTE

echo "=== 4. Install systemd unit ==="
scp deploy/systemd/astral-oracle.service "$HOST:/home/ubuntu/astral-oracle.service"
ssh "$HOST" "sudo install -m 644 /home/ubuntu/astral-oracle.service /etc/systemd/system/astral-oracle.service && sudo systemctl daemon-reload && sudo systemctl enable --now astral-oracle.service"

echo "=== 5. Verify local-only binding and health ==="
ssh "$HOST" "sleep 2; ss -ltnp | grep 8765 || true; echo '--- health ---'; curl -fsS --max-time 5 http://127.0.0.1:8765/health || echo 'HEALTH FAILED'"
