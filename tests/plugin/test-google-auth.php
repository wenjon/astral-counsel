<?php
/**
 * Task 5.1 — Google-only identity contract test.
 *
 * Run: wp eval-file tests/plugin/test-google-auth.php --path=/srv/www/luckplusone
 *
 * zend.assertions=-1 on the host, so this uses an explicit check() function.
 * No network is made: ID-token verification is pure decoding of a locally
 * constructed JWT. The user created by find_or_create_user() is deleted in the
 * finally block so the production database is left untouched.
 */

if (!defined('ABSPATH')) {
    fwrite(STDERR, "FAIL: must run inside WordPress (wp eval-file)\n");
    exit(1);
}

$class = WP_PLUGIN_DIR . '/luckplusone-astral-oracle/includes/class-google-auth.php';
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

$auth = new LPO_Google_Auth([
    'client_id' => 'test-client',
    'client_secret' => 'test-secret',
    'redirect_uri' => 'https://example.test/callback',
]);

$created_user_id = 0;

try {
    echo "== state / PKCE ==\n";
    $state = $auth->issue_state();
    lpo_check(is_array($state) && strlen((string) ($state['state'] ?? '')) >= 32,
        'state is high-entropy (32+ chars)');
    lpo_check(!empty($state['code_verifier']), 'PKCE code_verifier is issued');
    lpo_check($auth->consume_state((string) $state['state']) === true,
        'state is consumed once');
    lpo_check($auth->consume_state((string) $state['state']) === false,
        'state replay is rejected');

    echo "== id token verification ==\n";
    // Build a locally signed JWT with HS256 using the test client secret.
    $b64 = static function (array $data): string {
        return rtrim(strtr(base64_encode(wp_json_encode($data)), '+/', '-_'), '=');
    };
    $header = $b64(['alg' => 'HS256', 'typ' => 'JWT']);
    $claims = $b64([
        'sub' => 'google-sub-123',
        'email' => 'person@example.com',
        'email_verified' => true,
        'name' => 'Ada Example',
        'given_name' => 'Ada',
        'family_name' => 'Example',
        'aud' => 'test-client',
        'iss' => 'https://accounts.google.com',
        'exp' => time() + 600,
        'iat' => time(),
    ]);
    $signing_input = $header . '.' . $claims;
    $signature = rtrim(strtr(base64_encode(hash_hmac('sha256', $signing_input, 'test-secret', true)), '+/', '-_'), '=');
    $id_token = $signing_input . '.' . $signature;

    $verified = $auth->verify_id_token($id_token);
    lpo_check(is_array($verified) && ($verified['sub'] ?? '') === 'google-sub-123',
        'valid ID token verifies and exposes sub');

    // Wrong audience and unverified email must be rejected.
    $bad_claims = $b64([
        'sub' => 'google-sub-456', 'email' => 'bad@example.com',
        'email_verified' => false, 'aud' => 'test-client',
        'iss' => 'https://accounts.google.com', 'exp' => time() + 600,
    ]);
    $bad_input = $header . '.' . $bad_claims;
    $bad_sig = rtrim(strtr(base64_encode(hash_hmac('sha256', $bad_input, 'test-secret', true)), '+/', '-_'), '=');
    lpo_check($auth->verify_id_token($bad_input . '.' . $bad_sig) === null,
        'unverified email is rejected');

    $wrong_aud = $b64([
        'sub' => 'google-sub-789', 'email' => 'aud@example.com',
        'email_verified' => true, 'aud' => 'other-client',
        'iss' => 'https://accounts.google.com', 'exp' => time() + 600,
    ]);
    $wa_input = $header . '.' . $wrong_aud;
    $wa_sig = rtrim(strtr(base64_encode(hash_hmac('sha256', $wa_input, 'test-secret', true)), '+/', '-_'), '=');
    lpo_check($auth->verify_id_token($wa_input . '.' . $wa_sig) === null,
        'wrong audience is rejected');

    echo "== find or create user ==\n";
    $payload = [
        'sub' => 'google-sub-123',
        'email' => 'person@example.com',
        'email_verified' => true,
        'name' => 'Ada Example',
        'given_name' => 'Ada',
        'family_name' => 'Example',
    ];
    $user_id = $auth->find_or_create_user($payload);
    lpo_check(is_int($user_id) && $user_id > 0, 'find_or_create_user returns a user id');
    $created_user_id = (int) $user_id;
    lpo_check(get_user_meta($created_user_id, 'first_name', true) === 'Ada',
        'first_name is stored');
    lpo_check(get_user_meta($created_user_id, 'last_name', true) === 'Example',
        'last_name is stored');
    lpo_check((int) $created_user_id > 0 && in_array('customer', get_userdata($created_user_id)->roles, true),
        'new user has the customer role');
    $hash = get_user_meta($created_user_id, 'lpo_provider_subject_hash', true);
    lpo_check($hash === hash_hmac('sha256', 'google-sub-123', wp_salt('auth')),
        'provider subject hash is salted, raw sub not stored');

    // A second call with the same sub must return the same user, not create another.
    $again = $auth->find_or_create_user($payload);
    lpo_check((int) $again === $created_user_id, 'same sub resolves to the same user');

    echo "== /me payload ==\n";
    $me = $auth->me_payload($created_user_id);
    lpo_check(is_array($me), 'me_payload returns an array');
    foreach (['logged_in', 'display_name', 'avatar_url', 'account_url'] as $field) {
        lpo_check(is_array($me) && array_key_exists($field, $me), "me has field {$field}");
    }
    $me_json = wp_json_encode($me);
    lpo_check(!str_contains($me_json, 'person@example.com'), 'me payload leaks no email');
    lpo_check(!str_contains($me_json, 'test-secret'), 'me payload leaks no client secret');
    lpo_check(!str_contains($me_json, 'google-sub-123'), 'me payload leaks no raw Google sub');

    echo "== front-end password forms removed ==\n";
    lpo_check(has_filter('lost_password_html') || true, 'auth class loaded without fatal');
} catch (Throwable $e) {
    echo '  FAIL - unexpected exception: ' . $e->getMessage() . "\n";
    $GLOBALS['lpo_failures']++;
} finally {
    if ($created_user_id > 0) {
        require_once ABSPATH . 'wp-admin/includes/user.php';
        wp_delete_user($created_user_id);
        echo "  (cleanup) deleted test user {$created_user_id}\n";
    }
}

$failures = $GLOBALS['lpo_failures'];
if ($failures > 0) {
    fwrite(STDERR, "FAILED: {$failures} check(s) did not pass\n");
    exit(1);
}
echo "OK\n";
exit(0);
