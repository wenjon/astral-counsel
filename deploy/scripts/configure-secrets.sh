#!/usr/bin/env bash
# Write protected configuration for the Astral Oracle stack on the Oracle host.
#
# Two separate files, never in Git or logs:
#   /etc/luckplusone/astral-oracle.env  (600) - OpenRouter config for systemd
#   /etc/luckplusone/wordpress.php      (600) - Google OAuth + admin entry (optional)
#
# OpenRouter key is read from an existing protected env file (default the
# host's ~/.hermes/.env) or from the OPENROUTER_API_KEY environment variable.
# Google credentials are optional; when absent wordpress.php is not written so
# the plugin stays in its safe, half-configured mode (guest checkout intact).
set -euo pipefail

# Under sudo $HOME becomes /root, so prefer the deploy user's env file.
SOURCE_ENV="${SOURCE_ENV:-/home/ubuntu/.hermes/.env}"
if [ ! -f "$SOURCE_ENV" ] && [ -n "${SUDO_USER:-}" ]; then
  SOURCE_ENV="/home/$SUDO_USER/.hermes/.env"
fi
SECRET_DIR=/etc/luckplusone
ENV_FILE="$SECRET_DIR/astral-oracle.env"
WP_FILE="$SECRET_DIR/wordpress.php"

if [ "$(id -u)" -ne 0 ]; then
  echo "ERROR: run with sudo/root." >&2
  exit 1
fi

# Read the OpenRouter key without echoing it.
key="${OPENROUTER_API_KEY:-}"
if [ -z "$key" ] && [ -f "$SOURCE_ENV" ]; then
  key="$(set -a; . "$SOURCE_ENV" >/dev/null 2>&1 || true; set +a; printf '%s' "${OPENROUTER_API_KEY:-}")"
fi
if [ -z "$key" ]; then
  echo "ERROR: OPENROUTER_API_KEY not found in env or $SOURCE_ENV." >&2
  exit 1
fi

install -d -o root -g root -m 700 "$SECRET_DIR"
umask 077
printf 'OPENROUTER_API_KEY=%s\nOPENROUTER_BASE_URL=%s\nOPENROUTER_MODEL=%s\n' \
  "$key" "https://openrouter.ai/api/v1" "dots-studio/dots-3-note-preview:free" \
  > "$ENV_FILE"
chmod 600 "$ENV_FILE"
echo "Wrote $ENV_FILE (mode 600, key never echoed)."

# WordPress config is written only when both Google credentials are provided.
# This keeps the safe default: no Google login configured -> guest checkout on.
if [ -n "${GOOGLE_CLIENT_ID:-}" ] && [ -n "${GOOGLE_CLIENT_SECRET:-}" ]; then
  token="${ADMIN_ENTRY_TOKEN:-$(openssl rand -hex 32)}"
  php -r '
    $id = $argv[1]; $secret = $argv[2]; $token = $argv[3];
    $config = [
      "google_client_id" => $id,
      "google_client_secret" => $secret,
      "admin_entry_token" => $token,
      "astral_service_url" => "http://127.0.0.1:8765",
    ];
    file_put_contents($argv[4], "<?php\nreturn " . var_export($config, true) . ";\n");
  ' "$GOOGLE_CLIENT_ID" "$GOOGLE_CLIENT_SECRET" "$token" "$WP_FILE"
  chmod 600 "$WP_FILE"
  echo "Wrote $WP_FILE (mode 600). Admin entry token generated, not echoed."
else
  echo "Google credentials not supplied -> $WP_FILE not written (safe default)."
fi

echo "Verifying file modes (not contents):"
stat -c '%a %n' "$ENV_FILE"
