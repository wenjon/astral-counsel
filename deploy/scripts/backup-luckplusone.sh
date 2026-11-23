#!/usr/bin/env bash
set -euo pipefail

SITE_ROOT="${SITE_ROOT:-/srv/www/luckplusone}"
BACKUP_ROOT="${BACKUP_ROOT:-/home/ubuntu/backups/luckplusone}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
TARGET="$BACKUP_ROOT/$STAMP"

mkdir -p "$TARGET"
tar -C "$SITE_ROOT" -czf "$TARGET/wp-content.tar.gz" wp-content
# WP-CLI performs the export with mysqldump.
/usr/local/bin/wp db export "$TARGET/database.sql" --path="$SITE_ROOT"
cp /etc/nginx/nginx.conf "$TARGET/nginx.conf"
/usr/local/bin/wp option get woocommerce_enable_guest_checkout \
  --path="$SITE_ROOT" > "$TARGET/guest-checkout.txt" 2>/dev/null || true
/usr/local/bin/wp option get comment_registration \
  --path="$SITE_ROOT" > "$TARGET/comment-registration.txt" 2>/dev/null || true
printf '%s\n' "$TARGET"
