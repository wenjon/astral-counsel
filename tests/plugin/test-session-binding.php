<?php
/**
 * Oracle sessions bind to the signed-in WordPress user.
 *
 * Run on the Oracle host with:
 *   wp eval-file tests/plugin/test-session-binding.php --path=/srv/www/luckplusone
 *
 * Covers: create_session stamps the current user id; the associate route
 * binds an anonymous session to the signed-in user; anonymous sessions stay
 * unbound; permission requires nonce AND a signed-in user.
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
    fwrite(STDERR, "FAIL (RED): missing repository or rest controller class\n");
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
function lpo_code($response): string
{
    return is_wp_error($response) ? $response->get_error_code() : '';
}
function lpo_data($response)
{
    return $response instanceof WP_REST_Response ? $response->get_data() : null;
}
function lpo_request(string $route, array $params, string $nonce): WP_REST_Request
{
    $request = new WP_REST_Request('POST', $route);
    $request->set_param('nonce', $nonce);
    foreach ($params as $key => $value) {
        $request->set_param($key, $value);
    }
    return $request;
}

global $wpdb;
$repo = new LPO_Session_Repository($wpdb);
$repo->create_schema();

$transport = function (string $url, array $payload): array {
    if (str_contains($url, '/geocode')) {
        return ['status' => 200, 'body' => [[
            'display_name' => 'Austin, Texas, USA',
            'latitude' => 30.2672,
            'longitude' => -97.7431,
            'timezone' => 'America/Chicago',
        ]]];
    }
    if (str_contains($url, '/chart')) {
        return ['status' => 200, 'body' => ['precision' => 'exact', 'placements' => [], 'rising' => null, 'houses' => [], 'aspects' => []]];
    }
    if (str_contains($url, '/chat')) {
        return ['status' => 200, 'body' => ['content' => 'Welcome.']];
    }
    return ['status' => 404, 'body' => []];
};

$controller = new LPO_REST_Controller($repo, $transport);
$valid_nonce = wp_create_nonce('lpo_astral_rest');
$session_table = $wpdb->prefix . 'astral_sessions';
$max_id_before = (int) $wpdb->get_var("SELECT COALESCE(MAX(id), 0) FROM {$session_table}");
$user_table = $wpdb->users;

// A disposable subscriber used as the signed-in identity.
$synthetic_user_id = wp_insert_user([
    'user_login' => 'bind_test_' . wp_generate_password(8, false),
    'user_email' => 'bind-test-' . time() . '@example.com',
    'user_pass' => wp_generate_password(24, true, true),
    'role' => 'subscriber',
]);
$created_tokens = [];

try {
    echo "== permission: nonce + login ==\n";
    $no_login = $controller->verify_nonce_and_login(
        lpo_request('/luckplusone/astral/v1/sessions/x/associate', [], $valid_nonce)
    );
    lpo_check(is_wp_error($no_login) && lpo_code($no_login) === 'login_required',
        'associate permission rejects signed-out visitors');
    wp_set_current_user((int) $synthetic_user_id);
    // WP nonces are user-bound: a nonce minted while signed out does not
    // validate for the signed-in user. Mint a fresh one for this identity.
    $signed_nonce = wp_create_nonce('lpo_astral_rest');
    $with_login = $controller->verify_nonce_and_login(
        lpo_request('/luckplusone/astral/v1/sessions/x/associate', [], $signed_nonce)
    );
    lpo_check($with_login === true, 'associate permission accepts the signed-in user');
    $bad_nonce = $controller->verify_nonce_and_login(
        lpo_request('/luckplusone/astral/v1/sessions/x/associate', [], 'nope')
    );
    lpo_check(is_wp_error($bad_nonce), 'associate permission still checks the nonce');
    lpo_check(is_wp_error($controller->verify_nonce_and_login(
        lpo_request('/luckplusone/astral/v1/sessions/x/associate', [], $valid_nonce)
    )), 'nonce minted signed-out is rejected for the signed-in user');

    echo "== create_session stamps the user id ==\n";
    $created = $controller->create_session(lpo_request('/luckplusone/astral/v1/sessions', [
        'mode' => 'quick', 'locale' => 'en', 'birth_date' => '1990-05-14', 'birth_city' => 'Austin, Texas',
    ], $valid_nonce));
    $data = lpo_data($created);
    $bound_token = is_array($data) ? ($data['session_token'] ?? '') : '';
    $created_tokens[] = $bound_token;
    lpo_check($bound_token !== '', 'signed-in create_session returns a token');
    $row = $repo->find_by_token($bound_token);
    lpo_check($row && (int) $row->user_id === (int) $synthetic_user_id,
        'new session is owned by the signed-in user');

    echo "== anonymous sessions stay unbound ==\n";
    wp_set_current_user(0);
    $anon = $controller->create_session(lpo_request('/luckplusone/astral/v1/sessions', [
        'mode' => 'quick', 'locale' => 'en', 'birth_date' => '1991-02-02', 'birth_city' => 'Austin, Texas',
    ], $valid_nonce));
    $anon_data = lpo_data($anon);
    $anon_token = is_array($anon_data) ? ($anon_data['session_token'] ?? '') : '';
    $created_tokens[] = $anon_token;
    $anon_row = $repo->find_by_token($anon_token);
    lpo_check($anon_row && empty($anon_row->user_id), 'anonymous session has no user id');

    echo "== associate binds the anonymous session ==\n";
    wp_set_current_user((int) $synthetic_user_id);
    // Direct method calls bypass route attribute matching, so the token must
    // be set as an explicit param (the REST server would fill it from the URL).
    $assoc = $controller->associate_session(
        lpo_request('/luckplusone/astral/v1/sessions/' . $anon_token . '/associate', ['token' => $anon_token], $signed_nonce)
    );
    lpo_check(!is_wp_error($assoc) && (lpo_data($assoc)['associated'] ?? false) === true,
        'associate_session succeeds for the signed-in user');
    $bound_row = $repo->find_by_token($anon_token);
    lpo_check($bound_row && (int) $bound_row->user_id === (int) $synthetic_user_id,
        'the anonymous session now resolves to the user');

    echo "== associate rejects unknown tokens ==\n";
    $missing = $controller->associate_session(
        lpo_request('/luckplusone/astral/v1/sessions/' . str_repeat('e', 64) . '/associate',
            ['token' => str_repeat('e', 64)], $signed_nonce)
    );
    lpo_check(lpo_code($missing) === 'session_expired', 'unknown token returns session_expired');

    echo "== route registration ==\n";
    $controller->register_routes();
    $server = rest_get_server();
    $dispatched = $server->dispatch(
        lpo_request('/luckplusone/astral/v1/sessions/' . $anon_token . '/associate', [], 'nope')
    );
    lpo_check($dispatched->get_status() === 403, 'rest route exists and enforces the nonce');

} catch (Throwable $e) {
    echo '  FAIL - unexpected exception: ' . $e->getMessage() . "\n";
    $GLOBALS['lpo_failures']++;
} finally {
    wp_set_current_user(0);
    // Delete every session row created by this run.
    $wpdb->query($wpdb->prepare("DELETE FROM {$session_table} WHERE id > %d", $max_id_before));
    if (is_numeric($synthetic_user_id) && (int) $synthetic_user_id > 0) {
        require_once ABSPATH . 'wp-admin/includes/user.php';
        wp_delete_user((int) $synthetic_user_id);
        echo "  (cleanup) deleted test user {$synthetic_user_id}\n";
    }
    $left = $wpdb->get_var("SELECT COUNT(*) FROM {$session_table} WHERE id > {$max_id_before}");
    echo "  (cleanup) sessions above baseline remaining: {$left}\n";
}

$failures = $GLOBALS['lpo_failures'];
if ($failures > 0) {
    fwrite(STDERR, "FAILED: {$failures} check(s) did not pass\n");
    exit(1);
}
echo "OK\n";
exit(0);
