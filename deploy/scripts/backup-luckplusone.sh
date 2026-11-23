#!/usr/bin/env bash
set -euo pipefail

SITE_ROOT="${SITE_ROOT:-/srv/www/luckplusone}"
BACKUP_ROOT="${BACKUP_ROOT:-/home/ubuntu/backups/luckplusone}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
TARGET="$BACKUP_ROOT/$STAMP"

DRY_RUN=0
if [ "${1:-}" = "--dry-run" ]; then
  DRY_RUN=1
fi

if [ "$DRY_RUN" -eq 0 ]; then
  mkdir -p "$TARGET"
  tar -C "$SITE_ROOT" -czf "$TARGET/wp-content.tar.gz" wp-content
  /usr/local/bin/wp db export "$TARGET/database.sql" --path="$SITE_ROOT"
  cp /etc/nginx/nginx.conf "$TARGET/nginx.conf"
  /usr/local/bin/wp option get woocommerce_enable_guest_checkout \
    --path="$SITE_ROOT" > "$TARGET/guest-checkout.txt" 2>/dev/null || true
  /usr/local/bin/wp option get comment_registration \
    --path="$SITE_ROOT" > "$TARGET/comment-registration.txt" 2>/dev/null || true
else
  printf '+ mkdir -p %s\n' "$TARGET"
  printf '+ tar -> %s\n' "$TARGET/wp-content.tar.gz"
  printf '+ wp db export -> %s\n' "$TARGET/database.sql"
  printf '+ cp nginx -> %s\n' "$TARGET/nginx.conf"
  printf '+ wp option get woocommerce_enable_guest_checkout -> %s\n' \
    "$TARGET/guest-checkout.txt"
  printf '+ wp option get comment_registration -> %s\n' \
    "$TARGET/comment-registration.txt"
fi
printf '%s\n' "$TARGET"
