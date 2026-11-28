<?php
/**
 * Task 8.3 — resume an anonymous session after a page reload.
 *
 * Run on the Oracle host with:
 *   wp eval-file tests/plugin/test-session-resume.php --path=/srv/www/luckplusone
 *
 * The browser keeps only the session token in sessionStorage. On reload it
 * asks GET /sessions/{token} for the chart, history and turn count so the
 * conversation can be rebuilt. No model call and no network request is made:
 * the controller reads the repository only.
 *
 * zend.assertions=-1 on the host, so this uses an explicit check() function.
 */

if (!defined('ABSPATH')) {
    fwrite(STDERR, "FAIL: must run inside WordPress (wp eval-file)\n");
    exit(1);
}

$repo_class = WP_PLUGIN_DIR . '/luckplusone-astral-oracle/includes/class-session-repository.php';
$rest_class = WP_PLUGIN_DIR . '/luckplusone-astral-oracle/includes/class-rest-controller.php';
if (!file_exists($repo_class) || !file_exists($rest_class)) {
    fwrite(STDERR, "FAIL (RED): missing class file\n");
    exit(1);
}
require_once $repo_class;
require_once $rest_class;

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
$session_table = $wpdb->prefix . 'astral_sessions';
$max_id_before = (int) $wpdb->get_var("SELECT COALESCE(MAX(id), 0) FROM {$session_table}");

// A transport that never makes a real network request. It answers the
// geocode call with the same candidate list shape the FastAPI service uses.
$transport = function (string $url, array $payload): array {
    if (str_contains($url, '/geocode')) {
        return ['status' => 200, 'body' => [[
            'display_name' => 'Austin, Texas, USA',
            'latitude' => 30.2672,
            'longitude' => -97.7431,
        ]]];
    }
    if (str_contains($url, '/chart')) {
        return ['status' => 200, 'body' => [
            'precision' => 'exact',
            'placements' => ['sun' => ['sign' => 'leo']],
        ]];
    }
    if (str_contains($url, '/chat')) {
        return ['status' => 200, 'body' => ['content' => 'Where shall we begin?']];
    }
    return ['status' => 200, 'body' => ['content' => 'stub']];
};
$controller = new LPO_REST_Controller($repo, $transport);
$valid_nonce = wp_create_nonce('lpo_astral_rest');
$ip = '203.0.113.44';
$_SERVER['REMOTE_ADDR'] = $ip;

function lpo_request(string $route, array $params, string $nonce): WP_REST_Request
{
    $r = new WP_REST_Request('POST', $route);
    $r->set_param('nonce', $nonce);
    foreach ($params as $k => $v) {
        $r->set_param($k, $v);
    }
    return $r;
}

try {
    echo "== resume endpoint exists ==\n";
    lpo_check(method_exists($controller, 'resume_session'),
        'controller exposes resume_session()');

    // Create a session first.
    $created = $controller->create_session(lpo_request('/luckplusone/astral/v1/sessions', [
        'mode' => 'full', 'locale' => 'en', 'birth_date' => '1990-05-14',
        'birth_time' => '14:30', 'birth_city' => 'Austin, Texas',
    ], $valid_nonce));
    $data = $created instanceof WP_REST_Response ? $created->get_data() : null;
    $token = is_array($data) ? (string) ($data['session_token'] ?? '') : '';
    lpo_check($token !== '', 'session created for resume');

    echo "== resume by token ==\n";
    $req = new WP_REST_Request('GET', '/luckplusone/astral/v1/sessions/' . $token);
    $req->set_param('token', $token);
    $resume = $controller->resume_session($req);
    $rdata = $resume instanceof WP_REST_Response ? $resume->get_data() : null;
    lpo_check(is_array($rdata), 'resume returns a response');
    lpo_check(is_array($rdata) && !empty($rdata['chart']), 'resume includes the computed chart');
    lpo_check(is_array($rdata) && isset($rdata['messages']) && is_array($rdata['messages']),
        'resume includes the conversation history');
    lpo_check(is_array($rdata) && isset($rdata['turn_count']),
        'resume includes the turn count');

    echo "== unknown / expired token ==\n";
    $bad = new WP_REST_Request('GET', '/luckplusone/astral/v1/sessions/' . str_repeat('f', 64));
    $bad->set_param('token', str_repeat('f', 64));
    $badres = $controller->resume_session($bad);
    lpo_check(is_wp_error($badres) && $badres->get_error_code() === 'session_expired',
        'unknown token returns session_expired');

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
