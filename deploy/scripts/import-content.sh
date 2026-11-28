#!/usr/bin/env bash
# Import knowledge notes as private astral_note posts.
#
# Reads every JSON file in content/knowledge-notes/ and creates or updates a
# private post via wp eval-file using LPO_Knowledge_Notes::upsert_note(). The
# JSON files are never copied into a public web directory.
set -euo pipefail

SITE_ROOT="${SITE_ROOT:-/srv/www/luckplusone}"
PLUGIN_DIR="$SITE_ROOT/wp-content/plugins/luckplusone-astral-oracle"
CONTENT_DIR="${CONTENT_DIR:-content/knowledge-notes}"
WP_BIN="${WP_BIN:-/usr/local/bin/wp}"

if [ ! -d "$CONTENT_DIR" ]; then
  echo "content directory not found: $CONTENT_DIR" >&2
  exit 1
fi
if [ ! -f "$PLUGIN_DIR/includes/class-knowledge-notes.php" ]; then
  echo "knowledge notes class not deployed: $PLUGIN_DIR/includes/class-knowledge-notes.php" >&2
  exit 1
fi

# Build a one-off PHP importer in a temporary location outside the web root.
IMPORTER="$(mktemp /tmp/lpo-import-XXXXXX.php)"
cat > "$IMPORTER" <<'PHP'
<?php
require_once WP_PLUGIN_DIR . '/luckplusone-astral-oracle/includes/class-knowledge-notes.php';
LPO_Knowledge_Notes::register_post_type();
$dir = getenv('LPO_CONTENT_DIR');
$files = glob(rtrim($dir, '/') . '/*.json');
if (empty($files)) {
    fwrite(STDERR, "no JSON files in {$dir}\n");
    exit(1);
}
foreach ($files as $file) {
    $payload = json_decode(file_get_contents($file), true);
    if (!is_array($payload)) {
        fwrite(STDERR, "invalid JSON: {$file}\n");
        exit(1);
    }
    $id = LPO_Knowledge_Notes::upsert_note($payload);
    if (is_wp_error($id)) {
        fwrite(STDERR, "import failed for {$file}: " . $id->get_error_message() . "\n");
        exit(1);
    }
    echo "imported {$payload['slug']} -> post {$id}\n";
}
PHP

# The importer reads JSON from a path the WP user can access; copy content to
# a temporary readable location if the source is outside the web root.
REMOTE_CONTENT="$(mktemp -d /tmp/lpo-content-XXXXXX)"
cp "$CONTENT_DIR"/*.json "$REMOTE_CONTENT/"

cleanup() {
  rm -f "$IMPORTER"
  rm -rf "$REMOTE_CONTENT"
}
trap cleanup EXIT

# When run on the Oracle host, CONTENT_DIR is already local. LPO_CONTENT_DIR
# points the importer at the staged copy so no public path is ever referenced.
LPO_CONTENT_DIR="$REMOTE_CONTENT" "$WP_BIN" eval-file "$IMPORTER" --path="$SITE_ROOT"
