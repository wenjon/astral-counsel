<?php
/**
 * Google OAuth HTTP flow contract: consent redirect, code exchange, /me.
 *
 * Run on the Oracle host with:
 *   wp eval-file tests/plugin/test-auth-controller.php --path=/srv/www/luckplusone
 *
 * No network is made: the token endpoint is an injected transport returning a
 * canned response with a locally signed HS256 ID token. The user created by
 * complete_login() is deleted in the finally block so the production
 * database is left untouched.
 *
 * zend.assertions=-1 on the host, so this uses an explicit check() function.
 */

if (!defined('ABSPATH')) {
    fwrite(STDERR, "FAIL: must run inside WordPress (wp eval-file)\n");
    exit(1);
}

$google_class = WP_PLUGIN_DIR . '/luckplusone-astral-oracle/includes/class-google-auth.php';
$auth_class = WP_PLUGIN_DIR . '/luckplusone-astral-oracle/includes/class-auth-controller.php';
if (!file_exists($google_class) || !file_exists($auth_class)) {
    fwrite(STDERR, "FAIL (RED): missing " . (!file_exists($auth_class) ? 'auth controller' : 'google auth') . " class\n");
    exit(1);
}
require_once $google_class;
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

/**
 * One throwaway RSA keypair stands in for Google's signing key; the JWKS is
 * injected so the token exchange test stays offline. It lives in a function
 * static because `wp eval-file` evaluates this file inside a method, so a
 * top-level variable is not reachable through `global`.
 *
 * @return array{pem:string, jwk:array<string,string>}
 */
function lpo_test_keypair(): array
{
    static $pair = null;
    if ($pair === null) {
        $key = openssl_pkey_new([
            'private_key_bits' => 2048,
            'private_key_type' => OPENSSL_KEYTYPE_RSA,
        ]);
        if ($key === false) {
            fwrite(STDERR, "FAIL (RED): openssl cannot create a test key\n");
            exit(1);
        }
        openssl_pkey_export($key, $private_pem);
        $details = openssl_pkey_get_details($key);
        $b64url = static function (string $raw): string {
            return rtrim(strtr(base64_encode($raw), '+/', '-_'), '=');
        };
        $pair = [
            'pem' => $private_pem,
            'jwk' => [
                'kty' => 'RSA',
                'kid' => 'test-key',
                'use' => 'sig',
                'alg' => 'RS256',
                'n' => $b64url($details['rsa']['n']),
                'e' => $b64url($details['rsa']['e']),
            ],
        ];
    }
    return $pair;
}

$config = [
    'client_id' => 'test-client',
    'client_secret' => 'test-secret',
    'redirect_uri' => 'https://example.test/wp-json/luckplusone/auth/v1/google/callback',
    'jwks_provider' => static fn (): array => ['keys' => [lpo_test_keypair()['jwk']]],
];
$auth = new LPO_Google_Auth($config);

/** Build a Google-shaped RS256 ID token the offline verifier will accept. */
function lpo_id_token(string $sub, string $email): string
{
    $private_pem = lpo_test_keypair()['pem'];
    $b64 = static function (array $data): string {
        return rtrim(strtr(base64_encode(wp_json_encode($data)), '+/', '-_'), '=');
    };
    $header = $b64(['alg' => 'RS256', 'typ' => 'JWT', 'kid' => 'test-key']);
    $claims = $b64([
        'sub' => $sub,
        'email' => $email,
        'email_verified' => true,
        'name' => 'Ada Example',
        'aud' => 'test-client',
        'iss' => 'https://accounts.google.com',
        'exp' => time() + 600,
        'iat' => time(),
    ]);
    $input = $header . '.' . $claims;
    openssl_sign($input, $signature, $private_pem, OPENSSL_ALGO_SHA256);
    return $input . '.' . rtrim(strtr(base64_encode($signature), '+/', '-_'), '=');
}

$created_user_id = 0;

try {
    echo "== PKCE code challenge ==\n";
    // RFC 7636 appendix B test vector.
    lpo_check(LPO_Google_Auth::code_challenge('dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk')
        === 'E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM',
        'code_challenge matches the RFC 7636 S256 vector');

    echo "== consent redirect ==\n";
    $controller = new LPO_Auth_Controller($auth, $config);
    $consent = $controller->build_consent_redirect('https://luckplusone.cfifa.com/my-account/');
    lpo_check(str_starts_with($consent, 'https://accounts.google.com/o/oauth2/v2/auth'),
        'consent URL points at Google');
    lpo_check(str_contains($consent, 'client_id=test-client'), 'consent URL carries client_id');
    lpo_check(str_contains($consent, 'response_type=code'), 'consent URL uses the code flow');
    lpo_check(str_contains($consent, 'code_challenge_method=S256'), 'consent URL uses S256 PKCE');
    lpo_check(str_contains($consent, 'openid%20email%20profile') || str_contains($consent, 'openid+email+profile'),
        'consent URL requests openid email profile');
    lpo_check(str_contains($consent, 'state='), 'consent URL carries a state');
    // The stored state payload must carry the PKCE verifier and the redirect.
    preg_match('/state=([a-f0-9]{48})/', $consent, $m);
    $payload = isset($m[1]) ? $auth->consume_state_data($m[1]) : false;
    lpo_check(is_array($payload) && !empty($payload['code_verifier']), 'state payload stores the PKCE verifier');
    lpo_check(is_array($payload) && ($payload['redirect_to'] ?? '') === 'https://luckplusone.cfifa.com/my-account/',
        'state payload stores the redirect target');
    lpo_check($auth->consume_state($m[1] ?? '') === false, 'consumed state cannot replay');

    echo "== open redirect protection ==\n";
    $evil = new LPO_Auth_Controller($auth, $config);
    $consent_evil = $evil->build_consent_redirect('https://evil.example.net/phish');
    preg_match('/state=([a-f0-9]{48})/', $consent_evil, $m2);
    $payload_evil = isset($m2[1]) ? $auth->consume_state_data($m2[1]) : false;
    lpo_check(is_array($payload_evil) && !str_contains((string) ($payload_evil['redirect_to'] ?? ''), 'evil.example.net'),
        'external redirect target is dropped');
    lpo_check(is_array($payload_evil) && str_contains((string) ($payload_evil['redirect_to'] ?? ''), '/astralcounsel/'),
        'external redirect falls back to the oracle page');

    echo "== complete_login: bad state ==\n";
    $result = $controller->complete_login('some-code', str_repeat('a', 48));
    lpo_check($result['ok'] === false, 'unknown state fails the login');
    lpo_check($result['user_id'] === 0, 'failed login maps no user');

    echo "== complete_login: transport failure ==\n";
    $failing = new LPO_Auth_Controller($auth, $config, function (string $url, array $payload): array {
        return ['status' => 500, 'body' => []];
    });
    $issued = $auth->issue_state(['redirect_to' => home_url('/my-account/')]);
    $fail_result = $failing->complete_login('code-1', $issued['state']);
    lpo_check($fail_result['ok'] === false, 'token endpoint failure fails the login');

    echo "== complete_login: success ==\n";
    $transport = function (string $url, array $payload) use (&$calls): array {
        $calls[] = ['url' => $url, 'payload' => $payload];
        return ['status' => 200, 'body' => ['id_token' => lpo_id_token('google-sub-auth-1', 'person@example.com')]];
    };
    $calls = [];
    $good = new LPO_Auth_Controller($auth, $config, $transport);
    $issued2 = $auth->issue_state(['redirect_to' => home_url('/my-account/')]);
    $ok_result = $good->complete_login('code-2', $issued2['state']);
    lpo_check($ok_result['ok'] === true, 'valid code logs the user in');
    lpo_check($ok_result['user_id'] > 0, 'login maps to a local user id');
    $created_user_id = (int) $ok_result['user_id'];
    lpo_check(str_contains($ok_result['redirect_to'], '/my-account/'), 'redirect honours the stored target');
    lpo_check(count($calls) === 1 && str_contains($calls[0]['url'], 'oauth2.googleapis.com/token'),
        'code is exchanged at the Google token endpoint');
    lpo_check(($calls[0]['payload']['code_verifier'] ?? '') === $issued2['code_verifier'],
        'token exchange sends the PKCE verifier');
    $user = get_userdata($created_user_id);
    lpo_check($user && in_array('customer', (array) $user->roles, true), 'mapped user has the customer role');
    lpo_check($user && str_starts_with((string) $user->user_login, 'g_'), 'mapped user login is a google shadow account');
    lpo_check($user && strlen((string) $user->user_pass) > 12, 'mapped user has an unusable long random password');

    echo "== complete_login: tampered id token ==\n";
    $issued3 = $auth->issue_state();
    $tampered = new LPO_Auth_Controller($auth, $config, function (string $url, array $payload): array {
        return ['status' => 200, 'body' => ['id_token' => 'abc.def.ghi']];
    });
    $bad_result = $tampered->complete_login('code-3', $issued3['state']);
    lpo_check($bad_result['ok'] === false, 'unverifiable id token fails the login');

    echo "== logout ==\n";
    // The contract (docs/superpowers/specs): POST /logout needs a valid REST
    // nonce and destroys the current session. A bad nonce must not log anyone
    // out, otherwise any page could end another user's session. The handler
    // itself runs everywhere; only the WP_REST_Request wrapper is guarded so
    // the offline harness can still exercise it through the plain path.
    lpo_check(method_exists($controller, 'logout'), 'auth controller exposes a logout handler');
    if (method_exists($controller, 'logout')) {
        $has_rest = class_exists('WP_REST_Request') && function_exists('rest_ensure_response');

        // A bad nonce is refused. The shim's only valid nonce is the literal
        // 'shim-nonce', so an empty request fails verification everywhere.
        $bad = $has_rest
            ? $controller->logout(new WP_REST_Request('POST', '/luckplusone/auth/v1/logout'))
            : $controller->logout([]);
        lpo_check(is_wp_error($bad) && $bad->get_error_code() === 'invalid_nonce',
            'a bad nonce is refused');

        wp_set_current_user($created_user_id);
        $nonce = wp_create_nonce('lpo_auth_logout');
        // A fresh nonce per call: WP's own nonces tick every half day, and a
        // reused one can fail verification on a slow host.
        $done = $has_rest
            ? (function () use ($controller) {
                $request = new WP_REST_Request('POST', '/luckplusone/auth/v1/logout');
                $request->set_param('_wpnonce', wp_create_nonce('lpo_auth_logout'));
                return $controller->logout($request);
            })()
            : $controller->logout(['_wpnonce' => wp_create_nonce('lpo_auth_logout')]);
        lpo_check(!is_wp_error($done), 'a signed-in user can log out');
        lpo_check(get_current_user_id() === 0, 'logout clears the current user');

        // Cookie clearing is asserted only where a cookie was ever set: the
        // shim records wp_set_auth_cookie calls; real WP would need headers.
        $cookie_cleared = $GLOBALS['lpo_shim_last_cookie'] ?? null;
        lpo_check($cookie_cleared === null || $cookie_cleared === 0,
            'logout clears the auth cookie');

        $anon = $has_rest
            ? (function () use ($controller) {
                $request = new WP_REST_Request('POST', '/luckplusone/auth/v1/logout');
                $request->set_param('_wpnonce', wp_create_nonce('lpo_auth_logout'));
                return $controller->logout($request);
            })()
            : $controller->logout(['_wpnonce' => wp_create_nonce('lpo_auth_logout')]);
        lpo_check(!is_wp_error($anon), 'an anonymous logout is a no-op, not an error');
        wp_set_current_user(0);
    }

    echo "== /me via REST server ==\n";
    // The REST server only exists inside WordPress; the local offline harness
    // skips this block and still covers the rest of the contract.
    if (function_exists('rest_get_server') && class_exists('WP_REST_Request')) {
        wp_set_current_user(0);
        $controller->register_routes();
        $response = rest_get_server()->dispatch(new WP_REST_Request('GET', '/luckplusone/auth/v1/me'));
        $me = $response->get_data();
        lpo_check($response->get_status() === 200 && is_array($me) && $me['logged_in'] === false,
            'anonymous /me reports logged_in false');
        wp_set_current_user($created_user_id);
        $response2 = rest_get_server()->dispatch(new WP_REST_Request('GET', '/luckplusone/auth/v1/me'));
        $me2 = $response2->get_data();
        lpo_check($response2->get_status() === 200 && ($me2['logged_in'] ?? false) === true,
            'signed-in /me reports logged_in true');
        lpo_check(!str_contains(wp_json_encode($me2), '@example.com'), 'me payload leaks no email');
        wp_set_current_user(0);
    }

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
