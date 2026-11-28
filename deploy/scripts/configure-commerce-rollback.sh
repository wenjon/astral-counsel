#!/usr/bin/env bash
# Restore the original guest-checkout and comment settings.
set -euo pipefail
WP_PATH="${WP_PATH:-/srv/www/luckplusone}"
WP_BIN="${WP_BIN:-wp}"

"$WP_BIN" option update woocommerce_enable_guest_checkout yes --path="$WP_PATH"
"$WP_BIN" option update woocommerce_enable_checkout_login_reminder no --path="$WP_PATH"
"$WP_BIN" option update comment_registration 0 --path="$WP_PATH"
echo "Rolled back guest checkout and comment registration to their original values."
