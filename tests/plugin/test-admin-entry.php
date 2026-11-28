<?php
/**
 * Task 5.2 — private admin entry contract test.
 *
 * Run: wp eval-file tests/plugin/test-admin-entry.php --path=/srv/www/luckplusone
 *
 * zend.assertions=-1 on the host, so this uses an explicit check() function.
 * All rate-limit state is held in transients keyed by a synthetic IP and is
 * deleted in the finally block.
 */

if (!defined('ABSPATH')) {
    fwrite(STDERR, "FAIL: must run inside WordPress (wp eval-file)\n");
    exit(1);
}

$class = WP_PLUGIN_DIR . '/luckplusone-astral-oracle/includes/class-admin-entry.php';
if (!file_exists($class)) {
    fwrite(STDERR, "FAIL (RED): missing {$class}\n");
    exit(1);
}
require_once $class;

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

$token = 'secret-token-for-test';
$entry = new LPO_Admin_Entry($token);
$ip = '198.51.100.8'; // RFC 5737 documentation address

try {
    echo "== hidden path ==\n";
    lpo_check($entry->is_valid_path('/wp-login.php') === false,
        'default /wp-login.php is not a valid entry');
    lpo_check($entry->is_valid_path('/wp-admin/') === false,
        'default /wp-admin/ is not a valid entry');
    lpo_check($entry->is_valid_path('/ops/' . $token) === true,
        'the secret path is accepted');
    lpo_check($entry->is_valid_path('/ops/wrong-token') === false,
        'a wrong secret path is rejected');
    lpo_check($entry->is_valid_path('/ops/' . $token . '/extra') === false,
        'the secret path does not match prefixes');

    echo "== token never leaks ==\n";
    $robots = $entry->filter_robots("User-agent: *\nDisallow:\n");
    lpo_check(!str_contains($robots, $token), 'robots.txt does not contain the entry token');
    lpo_check(!str_contains($entry->filter_robots(''), $token),
        'empty robots text stays token-free');

    echo "== rate limit ==\n";
    lpo_check($entry->is_rate_limited($ip) === false, 'initial request is not limited');
    for ($i = 0; $i < 4; $i++) {
        $entry->record_failure($ip);
    }
    lpo_check($entry->is_rate_limited($ip) === false,
        'four failures are still under the limit');
    $entry->record_failure($ip);
    lpo_check($entry->is_rate_limited($ip) === true,
        'five failures within 15 minutes trigger the limit');
    lpo_check($entry->is_rate_limited('198.51.100.9') === false,
        'the limit is per IP');

    echo "== nonce gate ==\n";
    lpo_check($entry->verify_submission_nonce('bad-nonce') === false,
        'invalid submission nonce is rejected');
    $good = wp_create_nonce('lpo_admin_entry');
    lpo_check($entry->verify_submission_nonce($good) === true,
        'valid submission nonce is accepted');
} catch (Throwable $e) {
    echo '  FAIL - unexpected exception: ' . $e->getMessage() . "\n";
    $GLOBALS['lpo_failures']++;
} finally {
    // Clear all transients this run created.
    $entry->clear_rate_state($ip);
    $entry->clear_rate_state('198.51.100.9');
}

$failures = $GLOBALS['lpo_failures'];
if ($failures > 0) {
    fwrite(STDERR, "FAILED: {$failures} check(s) did not pass\n");
    exit(1);
}
echo "OK\n";
exit(0);
