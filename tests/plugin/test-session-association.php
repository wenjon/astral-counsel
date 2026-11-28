<?php
/**
 * Task 5.3 — anonymous session association and Google-only form hiding.
 *
 * Run: wp eval-file tests/plugin/test-session-association.php --path=/srv/www/luckplusone
 *
 * zend.assertions=-1 on the host, so this uses an explicit check() function.
 * No user is created and every session row is deleted in the finally block.
 */

if (!defined('ABSPATH')) {
    fwrite(STDERR, "FAIL: must run inside WordPress (wp eval-file)\n");
    exit(1);
}

$repo_class = WP_PLUGIN_DIR . '/luckplusone-astral-oracle/includes/class-session-repository.php';
$auth_class = WP_PLUGIN_DIR . '/luckplusone-astral-oracle/includes/class-google-auth.php';
if (!file_exists($repo_class) || !file_exists($auth_class)) {
    fwrite(STDERR, "FAIL (RED): missing identity classes\n");
    exit(1);
}
require_once $repo_class;
require_once $auth_class;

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
$repo = new LPO_Session_Repository($wpdb);
$repo->create_schema();

if (!method_exists($repo, 'associate_user')) {
    fwrite(STDERR, "FAIL (RED): LPO_Session_Repository::associate_user() is missing\n");
    exit(1);
}

$session_table = $wpdb->prefix . 'astral_sessions';
$max_id_before = (int) $wpdb->get_var("SELECT COALESCE(MAX(id), 0) FROM {$session_table}");

try {
    echo "== anonymous then associate ==\n";
    $created = $repo->create([
        'mode' => 'quick',
        'locale' => 'en',
        'chart' => ['placements' => []],
        'history' => [],
        'ip' => '203.0.113.20',
    ]);
    lpo_check(!empty($created['token']), 'anonymous session created with no user_id');
    $token = (string) ($created['token'] ?? '');
    $before = $repo->find_by_token($token);
    lpo_check(($before->user_id ?? null) == null, 'new session has no associated user');

    // Use a synthetic user id: association stores the FK, it does not require
    // the user to exist for this check.
    $synthetic_user_id = 987654;
    lpo_check($repo->associate_user($token, $synthetic_user_id) === true,
        'associate_user() succeeds');
    $after = $repo->find_by_token($token);
    lpo_check((int) ($after->user_id ?? 0) === $synthetic_user_id,
        'session now resolves to the associated user_id');

    echo "== bad token ==\n";
    lpo_check($repo->associate_user('does-not-exist', $synthetic_user_id) === false,
        'associating an unknown token fails');

    echo "== Google-only forms ==\n";
    $auth = new LPO_Google_Auth([
        'client_id' => 'c', 'client_secret' => 's', 'redirect_uri' => 'https://example.test/',
    ]);
    $auth->remove_password_forms();
    lpo_check(has_filter('show_password_fields') !== false,
        'show_password_fields filter is registered');
    lpo_check(apply_filters('show_password_fields', true) === false,
        'password fields are hidden on the front end');
} catch (Throwable $e) {
    echo '  FAIL - unexpected exception: ' . $e->getMessage() . "\n";
    $GLOBALS['lpo_failures']++;
} finally {
    $wpdb->query($wpdb->prepare("DELETE FROM {$session_table} WHERE id > %d", $max_id_before));
}

$failures = $GLOBALS['lpo_failures'];
if ($failures > 0) {
    fwrite(STDERR, "FAILED: {$failures} check(s) did not pass\n");
    exit(1);
}
echo "OK\n";
exit(0);
