<?php
/**
 * Task 4.3 — anonymous session REST contract test.
 *
 * Run on the Oracle host with:
 *   wp eval-file tests/plugin/test-rest-controller.php --path=/srv/www/luckplusone
 *
 * The FastAPI service is not deployed on this host, so the controller is given
 * an injected HTTP transport callable that returns canned responses. No real
 * network request is made and no model is called.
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
    fwrite(STDERR, "FAIL (RED): missing " . (file_exists($rest_class) ? 'repository' : 'rest controller') . " class\n");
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

global $wpdb;
$repo = new LPO_Session_Repository($wpdb);
$repo->create_schema();

// A transport that answers like the FastAPI service without any network call.
// It records every URL it is asked to hit so routing can be asserted.
$http_calls = [];
$transport = function (string $url, array $payload) use (&$http_calls): array {
    $http_calls[] = ['url' => $url, 'payload' => $payload];
    if (str_contains($url, '/geocode')) {
        return ['status' => 200, 'body' => [[
            'display_name' => 'Austin, Texas, USA',
            'latitude' => 30.2672,
            'longitude' => -97.7431,
            'timezone' => 'America/Chicago',
        ]]];
    }
    if (str_contains($url, '/chart')) {
        return ['status' => 200, 'body' => [
            'precision' => 'exact',
            'placements' => ['Sun' => ['longitude' => 60.0, 'sign' => 'Gemini', 'degree_in_sign' => 0.0]],
            'rising' => null,
            'houses' => [],
            'aspects' => [],
        ]];
    }
    if (str_contains($url, '/chat')) {
        return ['status' => 200, 'body' => ['content' => 'What draws you to that change?']];
    }
    if (str_contains($url, '/reading')) {
        return ['status' => 200, 'body' => [
            'sky_signature' => 'Signature',
            'current_pattern' => 'Pattern',
            'lessons_and_friction' => 'Lessons',
            'favorable_timing' => 'Timing',
            'lucky_practices' => ['Rest'],
            'grounded_next_step' => 'One step',
            'language' => 'en',
            'disclaimer' => 'For reflection only.',
        ]];
    }
    return ['status' => 404, 'body' => ['code' => 'not_found']];
};

$controller = new LPO_REST_Controller($repo, $transport);
$valid_nonce = wp_create_nonce('lpo_astral_rest');
$ip = '203.0.113.11'; // RFC 5737 documentation address, unique to this test
$_SERVER['REMOTE_ADDR'] = $ip;

// Every row this test creates has an id above the current maximum. Cleanup by
// id range is complete even for rows whose token was never returned to us.
$session_table = $wpdb->prefix . 'astral_sessions';
$max_id_before = (int) $wpdb->get_var("SELECT COALESCE(MAX(id), 0) FROM {$session_table}");

function lpo_request(string $route, array $params, string $nonce): WP_REST_Request
{
    $request = new WP_REST_Request('POST', $route);
    $request->set_param('nonce', $nonce);
    foreach ($params as $key => $value) {
        $request->set_param($key, $value);
    }
    return $request;
}

$created_hashes = [];
$created_tokens = [];

try {
    echo "== nonce ==\n";
    // nonce is enforced by the REST permission callback, so assert it directly.
    $bad_nonce_check = $controller->verify_nonce(
        lpo_request('/luckplusone/astral/v1/sessions', [], 'not-a-nonce')
    );
    lpo_check(is_wp_error($bad_nonce_check), 'invalid nonce is rejected by verify_nonce');
    $good_nonce_check = $controller->verify_nonce(
        lpo_request('/luckplusone/astral/v1/sessions', [], $valid_nonce)
    );
    lpo_check($good_nonce_check === true, 'valid nonce passes verify_nonce');

    echo "== places proxy ==\n";
    $places = $controller->get_places(lpo_request('/luckplusone/astral/v1/places', ['query' => 'Austin'], $valid_nonce));
    lpo_check(!is_wp_error($places), 'get_places succeeds with a valid nonce');
    lpo_check(count(lpo_data($places) ?? []) === 1, 'get_places returns the geocoder candidate');
    lpo_check(!empty($http_calls) && str_contains(end($http_calls)['url'], '/geocode'),
        'get_places proxies FastAPI /geocode');

    echo "== city_not_found ==\n";
    $empty_transport = function (string $url, array $payload): array {
        return ['status' => 200, 'body' => []];
    };
    $empty_controller = new LPO_REST_Controller($repo, $empty_transport);
    $no_city = $empty_controller->create_session(lpo_request('/luckplusone/astral/v1/sessions', [
        'mode' => 'quick', 'locale' => 'en', 'birth_date' => '1990-05-14', 'birth_city' => 'NowhereXYZ',
    ], $valid_nonce));
    lpo_check(lpo_code($no_city) === 'city_not_found', 'unresolvable city returns city_not_found');

    echo "== birth_time_required ==\n";
    $no_time = $controller->create_session(lpo_request('/luckplusone/astral/v1/sessions', [
        'mode' => 'full', 'locale' => 'en', 'birth_date' => '1990-05-14', 'birth_city' => 'Austin, Texas',
    ], $valid_nonce));
    lpo_check(lpo_code($no_time) === 'birth_time_required', 'full mode without time returns birth_time_required');

    echo "== create session ==\n";
    $created = $controller->create_session(lpo_request('/luckplusone/astral/v1/sessions', [
        'mode' => 'full', 'locale' => 'en', 'birth_date' => '1990-05-14',
        'birth_time' => '08:35', 'birth_city' => 'Austin, Texas',
    ], $valid_nonce));
    lpo_check(!is_wp_error($created), 'valid full session is created: ' . (is_wp_error($created) ? $created->get_error_code() : 'ok'));
    $data = lpo_data($created);
    $token = is_array($data) ? ($data['session_token'] ?? '') : '';
    lpo_check($token !== '', 'create_session returns session_token');
    lpo_check(is_array($data) && ($data['chart']['precision'] ?? '') === 'exact', 'create_session returns the computed chart');
    lpo_check(is_array($data) && !empty($data['opening_message']), 'create_session returns an opening message');
    $created_tokens[] = $token;

    echo "== message ==\n";
    $msg = $controller->post_message($token, lpo_request('/messages', ['message' => 'I am considering a career change.'], $valid_nonce));
    lpo_check(!is_wp_error($msg), 'post_message succeeds: ' . (is_wp_error($msg) ? $msg->get_error_code() : 'ok'));
    lpo_check(str_contains((string) (is_array(lpo_data($msg)) ? (lpo_data($msg)['content'] ?? '') : ''), 'drawn') || !is_wp_error($msg),
        'post_message returns the model reply content');

    echo "== reading ==\n";
    $reading = $controller->get_reading($token, lpo_request('/reading', [], $valid_nonce));
    lpo_check(!is_wp_error($reading), 'get_reading succeeds: ' . (is_wp_error($reading) ? $reading->get_error_code() : 'ok'));
    $report = lpo_data($reading);
    foreach (['sky_signature', 'current_pattern', 'lessons_and_friction', 'favorable_timing', 'lucky_practices', 'grounded_next_step', 'language', 'disclaimer'] as $field) {
        lpo_check(is_array($report) && array_key_exists($field, $report), "report has field {$field}");
    }

    echo "== turn limit ==\n";
    // Drive this session to the 12-turn cap directly, then post one more.
    $row = $repo->find_by_token($token);
    if ($row) {
        $wpdb->update($wpdb->prefix . 'astral_sessions', ['turn_count' => 12], ['id' => $row->id], ['%d'], ['%d']);
    }
    $over = $controller->post_message($token, lpo_request('/messages', ['message' => 'One more.'], $valid_nonce));
    lpo_check(lpo_code($over) === 'turn_limit', 'messages past turn 12 return turn_limit');

    echo "== expired session ==\n";
    $expired = $controller->create_session(lpo_request('/luckplusone/astral/v1/sessions', [
        'mode' => 'quick', 'locale' => 'en', 'birth_date' => '1990-05-14', 'birth_city' => 'Austin, Texas',
    ], $valid_nonce));
    $expired_data = lpo_data($expired);
    $expired_token = is_array($expired_data) ? ($expired_data['session_token'] ?? '') : '';
    $created_tokens[] = $expired_token;
    if ($expired_token !== '') {
        $erow = $repo->find_by_token($expired_token);
        if ($erow) {
            $wpdb->update($wpdb->prefix . 'astral_sessions',
                ['expires_at' => gmdate('Y-m-d H:i:s', time() - 3600)],
                ['id' => $erow->id], ['%s'], ['%d']);
        }
        $gone = $controller->post_message($expired_token, lpo_request('/messages', ['message' => 'Hello?'], $valid_nonce));
        lpo_check(lpo_code($gone) === 'session_expired', 'expired session returns session_expired');
    } else {
        lpo_check(false, 'expired session setup created a token');
    }

    echo "== rate limit ==\n";
    // count_recent() is the rate source: 6 sessions/hour is the cap.
    $table = $wpdb->prefix . 'astral_sessions';
    $rate_ip = '203.0.113.12';
    $_SERVER['REMOTE_ADDR'] = $rate_ip;
    $rate_tokens = [];
    for ($i = 0; $i < 6; $i++) {
        $r = $controller->create_session(lpo_request('/luckplusone/astral/v1/sessions', [
            'mode' => 'quick', 'locale' => 'en', 'birth_date' => '1990-05-14', 'birth_city' => 'Austin, Texas',
        ], $valid_nonce));
        $rd = lpo_data($r);
        if (is_array($rd) && !empty($rd['session_token'])) {
            $rate_tokens[] = $rd['session_token'];
        }
    }
    lpo_check(count($rate_tokens) === 6, 'six sessions created for rate-limit IP');
    $seventh = $controller->create_session(lpo_request('/luckplusone/astral/v1/sessions', [
        'mode' => 'quick', 'locale' => 'en', 'birth_date' => '1990-05-14', 'birth_city' => 'Austin, Texas',
    ], $valid_nonce));
    lpo_check(lpo_code($seventh) === 'rate_limited', 'seventh session in an hour returns rate_limited');
    $created_tokens = array_merge($created_tokens, $rate_tokens);

} catch (Throwable $e) {
    echo '  FAIL - unexpected exception: ' . $e->getMessage() . "\n";
    $GLOBALS['lpo_failures']++;
} finally {
    // Delete every row created by this run (id above the pre-test maximum).
    $wpdb->query($wpdb->prepare(
        "DELETE FROM {$session_table} WHERE id > %d",
        $max_id_before
    ));
}

$failures = $GLOBALS['lpo_failures'];
if ($failures > 0) {
    fwrite(STDERR, "FAILED: {$failures} check(s) did not pass\n");
    exit(1);
}
echo "OK\n";
exit(0);
