#!/usr/bin/env bash
# Apply the Google-only checkout/comment options — but ONLY when a complete
# Google OAuth client is configured. Disabling guest checkout without a working
# sign-in would lock customers out, so this script refuses to do that.
#
# Usage:
#   WP_PATH=/srv/www/luckplusone bash deploy/scripts/configure-commerce.sh
#   DRY_RUN=1 bash deploy/scripts/configure-commerce.sh   # show what would change
set -euo pipefail

WP_PATH="${WP_PATH:-/srv/www/luckplusone}"
WP_BIN="${WP_BIN:-wp}"
DRY_RUN="${DRY_RUN:-0}"

have_option() {
  "$WP_BIN" option get "$1" --path="$WP_PATH" 2>/dev/null | grep -q .
}

# A configured client can come from a WP option or a PHP constant defined in
# wp-config.php. Check both without ever printing the values.
client_ready() {
  local id secret
  id="$($WP_BIN eval 'echo (defined("LPO_GOOGLE_CLIENT_ID") ? constant("LPO_GOOGLE_CLIENT_ID") : get_option("google_client_id", ""));' --path="$WP_PATH" 2>/dev/null || true)"
  secret="$($WP_BIN eval 'echo (defined("LPO_GOOGLE_CLIENT_SECRET") ? constant("LPO_GOOGLE_CLIENT_SECRET") : get_option("google_client_secret", ""));' --path="$WP_PATH" 2>/dev/null || true)"
  [ -n "$id" ] && [ -n "$secret" ]
}

if ! client_ready; then
  echo "SKIP: Google OAuth client is not fully configured; guest checkout stays enabled."
  echo "      Set LPO_GOOGLE_CLIENT_ID and LPO_GOOGLE_CLIENT_SECRET (or WP options) then re-run."
  exit 0
fi

echo "Google OAuth client present -> enforcing Google-only checkout and comments."
apply() {
  local key="$1" value="$2"
  if [ "$DRY_RUN" = "1" ]; then
    echo "  would set ${key}=${value}"
  else
    "$WP_BIN" option update "$key" "$value" --path="$WP_PATH"
    echo "  set ${key}=${value}"
  fi
}

apply woocommerce_enable_guest_checkout no
apply woocommerce_enable_checkout_login_reminder yes
apply comment_registration 1

echo "Done. Rollback with configure-commerce-rollback.sh if needed."
