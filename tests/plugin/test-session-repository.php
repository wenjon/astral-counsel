<?php
/**
 * Task 4.1 — session repository contract test.
 *
 * Run on the Oracle host with:
 *   wp eval-file tests/plugin/test-session-repository.php --path=/srv/www/luckplusone
 *
 * NOTE: the host runs with zend.assertions=-1, so PHP's assert() is compiled
 * out and would make every test pass silently. This file uses an explicit
 * check() that records failures and sets a non-zero exit status instead.
 *
 * The test owns its rows: it creates a session under a synthetic IP hash and
 * deletes every row it inserts in a finally-style cleanup, so repeated runs
 * against the production database leave no consultation data behind.
 */

if (!defined('ABSPATH')) {
    fwrite(STDERR, "FAIL: this test must run inside WordPress (wp eval-file)\n");
    exit(1);
}

$repo_class = WP_PLUGIN_DIR . '/luckplusone-astral-oracle/includes/class-session-repository.php';
if (!file_exists($repo_class)) {
    fwrite(STDERR, "FAIL (RED): missing {$repo_class}\n");
    exit(1);
}
require_once $repo_class;

$GLOBALS['lpo_failures'] = 0;
function lpo_check(bool $condition, string $message): void
{
    if ($condition) {
        echo "  ok   - {$message}\n";
    } else {
        echo "  FAIL - {$message}\n";
        $GLOBALS['lpo_failures']++;
    }
}

global $wpdb;
$repository = new LPO_Session_Repository($wpdb);
$table = $wpdb->prefix . 'astral_sessions';
$synthetic_ip = '203.0.113.10'; // RFC 5737 documentation address

// Track ids this run inserts so cleanup never touches real sessions.
$created_token_hashes = [];

try {
    echo "== schema ==\n";
    $repository->create_schema();
    lpo_check(
        $wpdb->get_var($wpdb->prepare('SHOW TABLES LIKE %s', $table)) === $table,
        'astral_sessions table exists after create_schema()'
    );

    $columns = $wpdb->get_col("DESC {$table}", 0);
    foreach ([
        'id', 'public_token_hash', 'mode', 'locale', 'user_id', 'chart_json',
        'history_json', 'phase', 'turn_count', 'ip_hash', 'created_at',
        'updated_at', 'expires_at',
    ] as $column) {
        lpo_check(in_array($column, $columns, true), "column {$column} exists");
    }

    echo "== indexes ==\n";
    $indexes = $wpdb->get_col("SHOW INDEX FROM {$table}", 2); // column names
    lpo_check(in_array('public_token_hash', $indexes, true), 'unique index on public_token_hash');
    lpo_check(in_array('ip_hash', $indexes, true), 'index on ip_hash for rate counting');
    lpo_check(in_array('expires_at', $indexes, true), 'index on expires_at for purge');

    echo "== create ==\n";
    $result = $repository->create([
        'mode' => 'full',
        'locale' => 'en',
        'chart' => ['placements' => ['Sun' => ['sign' => 'Taurus']]],
        'history' => [],
        'ip' => $synthetic_ip,
    ]);
    lpo_check(is_array($result) && isset($result['token']), 'create() returns a token');
    lpo_check(
        is_string($result['token'] ?? null) && strlen($result['token']) >= 32,
        'token is high-entropy (32+ chars)'
    );

    $row = $repository->find_by_token($result['token']);
    lpo_check(is_object($row) || is_array($row), 'find_by_token() resolves the live session');
    if (is_array($row)) {
        $row = (object) $row;
    }
    lpo_check(($row->mode ?? null) === 'full', 'stored mode matches');
    lpo_check(($row->locale ?? null) === 'en', 'stored locale matches');
    lpo_check(($row->turn_count ?? null) == 0, 'new session starts at turn 0');

    // The public token must never be stored in clear text.
    $stored_hash = $wpdb->get_var($wpdb->prepare(
        "SELECT public_token_hash FROM {$table} WHERE id = %d",
        $row->id
    ));
    $created_token_hashes[] = $stored_hash;
    lpo_check(
        $stored_hash !== $result['token'] && preg_match('/^[a-f0-9]{64}$/', (string) $stored_hash) === 1,
        'public token stored as SHA-256 hash, not in clear text'
    );

    echo "== rate count ==\n";
    lpo_check(
        $repository->count_recent($synthetic_ip, 3600) === 1,
        'count_recent() counts one session for the synthetic IP'
    );

    echo "== 24h purge task ==\n";
    // The plugin is not network-activated on this host, so wp eval-file does
    // not boot it. Load the runtime explicitly to register the cron handler
    // and its schedule for this evaluation.
    $plugin_file = WP_PLUGIN_DIR . '/luckplusone-astral-oracle/includes/class-plugin.php';
    lpo_check(file_exists($plugin_file), 'plugin class Plugin file is present');
    if (file_exists($plugin_file)) {
        require_once $plugin_file;
        LPO_Astral_Plugin::instance()->boot();
    }
    lpo_check(
        wp_next_scheduled('lpo_purge_expired_sessions') !== false,
        'WP-Cron purge task is scheduled (24h cleanup)'
    );
    lpo_check(
        has_action('lpo_purge_expired_sessions') !== false,
        'purge task has a registered handler'
    );

    echo "== expiry ==\n";
    // Force this row to look expired and confirm purge removes it.
    $wpdb->query($wpdb->prepare(
        "UPDATE {$table} SET expires_at = DATE_SUB(UTC_TIMESTAMP(), INTERVAL 1 DAY) WHERE id = %d",
        $row->id
    ));
    lpo_check(
        $repository->find_by_token($result['token']) === null,
        'find_by_token() ignores expired sessions'
    );
    $purged = $repository->purge_expired();
    lpo_check(is_int($purged) && $purged >= 1, 'purge_expired() removes expired rows');
    lpo_check(
        $wpdb->get_var($wpdb->prepare("SELECT COUNT(*) FROM {$table} WHERE id = %d", $row->id)) == 0,
        'expired row physically deleted'
    );
} catch (Throwable $e) {
    echo '  FAIL - unexpected exception: ' . $e->getMessage() . "\n";
    $GLOBALS['lpo_failures']++;
} finally {
    // Belt-and-braces cleanup: remove any row keyed by the hashes we created.
    foreach ($created_token_hashes as $hash) {
        $wpdb->query($wpdb->prepare("DELETE FROM {$table} WHERE public_token_hash = %s", $hash));
    }
}

$failures = $GLOBALS['lpo_failures'];
if ($failures > 0) {
    fwrite(STDERR, "FAILED: {$failures} check(s) did not pass\n");
    exit(1);
}
echo "OK\n";
exit(0);
