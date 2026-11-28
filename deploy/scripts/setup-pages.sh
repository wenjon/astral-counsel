#!/usr/bin/env bash
# Create/update the bilingual oracle pages via WP-CLI.
set -euo pipefail

SITE_ROOT="${SITE_ROOT:-/srv/www/luckplusone}"
WP_BIN="${WP_BIN:-/usr/local/bin/wp}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

"$WP_BIN" eval-file "$SCRIPT_DIR/setup-pages.php" --path="$SITE_ROOT"
