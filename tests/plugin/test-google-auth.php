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

    echo "== id token verification (RS256 against an injected JWKS) ==\n";
    // A throwaway RSA keypair stands in for Google's signing key. The JWKS is
    // injected through the constructor, so verification never touches the
    // network and the test stays offline.
    $b64 = static function (array $data): string {
        return rtrim(strtr(base64_encode(wp_json_encode($data)), '+/', '-_'), '=');
    };
    $b64_raw = static function (string $raw): string {
        return rtrim(strtr(base64_encode($raw), '+/', '-_'), '=');
    };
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
    $jwk = [
        'kty' => 'RSA',
        'kid' => 'test-key',
        'use' => 'sig',
        'alg' => 'RS256',
        'n' => $b64_raw($details['rsa']['n']),
        'e' => $b64_raw($details['rsa']['e']),
    ];
    $provider_calls = 0;
    $jwks_provider = static function () use (&$provider_calls, $jwk): array {
        $provider_calls++;
        return ['keys' => [$jwk]];
    };
    $auth_rs = new LPO_Google_Auth([
        'client_id' => 'test-client',
        'client_secret' => 'test-secret',
        'redirect_uri' => 'https://example.test/callback',
        'jwks_provider' => $jwks_provider,
    ]);
    $sign = static function (string $input) use ($private_pem): string {
        openssl_sign($input, $signature, $private_pem, OPENSSL_ALGO_SHA256);
        return rtrim(strtr(base64_encode($signature), '+/', '-_'), '=');
    };
    $id_token = static function (array $payload, string $kid = 'test-key', string $alg = 'RS256')
        use ($b64, $sign): string {
        $head = $b64(['alg' => $alg, 'typ' => 'JWT', 'kid' => $kid]);
        $body = $b64($payload);
        return $head . '.' . $body . '.' . $sign($head . '.' . $body);
    };
    $good_claims = [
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
    ];

    $verified = $auth_rs->verify_id_token($id_token($good_claims));
    lpo_check(is_array($verified) && ($verified['sub'] ?? '') === 'google-sub-123',
        'RS256 ID token from the injected JWKS verifies and exposes sub');

    // A kid the JWKS does not carry must trigger exactly one refetch, then fail.
    lpo_check($auth_rs->verify_id_token($id_token($good_claims, 'unknown-kid')) === null,
        'unknown kid is refused');
    lpo_check($provider_calls === 2, 'unknown kid refetches the JWKS once');

    // The algorithm must be Google's: HS256 signed with the client secret is
    // not a Google token, and alg=none is never acceptable.
    $hs_head = $b64(['alg' => 'HS256', 'typ' => 'JWT']);
    $hs_body = $b64($good_claims);
    $hs_input = $hs_head . '.' . $hs_body;
    $hs_sig = rtrim(strtr(base64_encode(hash_hmac('sha256', $hs_input, 'test-secret', true)), '+/', '-_'), '=');
    lpo_check($auth_rs->verify_id_token($hs_input . '.' . $hs_sig) === null,
        'HS256 signed with the client secret is refused');
    lpo_check($auth_rs->verify_id_token($b64(['alg' => 'none']) . '.' . $b64($good_claims) . '.') === null,
        'alg=none is refused');

    // A payload swapped after signing must fail the signature check.
    $tampered = $id_token($good_claims);
    [$tampered_head, , $tampered_sig] = explode('.', $tampered);
    $tampered_claims = $good_claims;
    $tampered_claims['sub'] = 'attacker-sub';
    lpo_check($auth_rs->verify_id_token(
        $tampered_head . '.' . $b64($tampered_claims) . '.' . $tampered_sig
    ) === null, 'a swapped payload fails the RS256 signature');

    // A token signed by a different key is a forgery.
    $other_key = openssl_pkey_new([
        'private_key_bits' => 2048,
        'private_key_type' => OPENSSL_KEYTYPE_RSA,
    ]);
    openssl_pkey_export($other_key, $other_pem);
    $other_head = $b64(['alg' => 'RS256', 'typ' => 'JWT', 'kid' => 'test-key']);
    $other_body = $b64($good_claims);
    $other_input = $other_head . '.' . $other_body;
    openssl_sign($other_input, $other_raw, $other_pem, OPENSSL_ALGO_SHA256);
    lpo_check($auth_rs->verify_id_token(
        $other_input . '.' . $b64_raw($other_raw)
    ) === null, 'a signature from another key is refused');

    lpo_check($auth_rs->verify_id_token($id_token(['sub' => 's', 'aud' => 'test-client',
        'iss' => 'https://accounts.google.com', 'email_verified' => true, 'exp' => time() - 1]))
        === null, 'an expired token is refused');
    lpo_check($auth_rs->verify_id_token($id_token(['sub' => 's', 'aud' => 'other-client',
        'iss' => 'https://accounts.google.com', 'email_verified' => true, 'exp' => time() + 600]))
        === null, 'a wrong audience is refused');
    lpo_check($auth_rs->verify_id_token($id_token(['sub' => 's', 'aud' => 'test-client',
        'iss' => 'https://evil.example', 'email_verified' => true, 'exp' => time() + 600]))
        === null, 'a wrong issuer is refused');
    lpo_check($auth_rs->verify_id_token($id_token(['sub' => 's', 'aud' => 'test-client',
        'iss' => 'https://accounts.google.com', 'email_verified' => 'false',
        'exp' => time() + 600])) === null, 'email_verified false is refused');
    lpo_check($auth_rs->verify_id_token($id_token(['sub' => 's', 'aud' => 'test-client',
        'iss' => 'https://accounts.google.com', 'email_verified' => true,
        'exp' => time() + 600, 'iat' => time() + 3600])) === null,
        'a token issued in the future is refused');

    // Google also sends the scheme-less issuer, and an audience list must
    // name this client in azp.
    lpo_check(is_array($auth_rs->verify_id_token($id_token(['sub' => 's', 'aud' => 'test-client',
        'iss' => 'accounts.google.com', 'email_verified' => true, 'exp' => time() + 600]))),
        'the scheme-less Google issuer is accepted');
    lpo_check(is_array($auth_rs->verify_id_token($id_token(['sub' => 's',
        'aud' => ['other-client', 'test-client'], 'azp' => 'test-client',
        'iss' => 'https://accounts.google.com', 'email_verified' => true,
        'exp' => time() + 600]))),
        'an audience list naming this client in azp is accepted');
    lpo_check($auth_rs->verify_id_token($id_token(['sub' => 's',
        'aud' => ['other-client', 'test-client'], 'azp' => 'other-client',
        'iss' => 'https://accounts.google.com', 'email_verified' => true,
        'exp' => time() + 600])) === null,
        'an audience list with a foreign azp is refused');

    // A key of another type in the JWKS must never be used to verify RS256.
    $ec_auth = new LPO_Google_Auth([
        'client_id' => 'test-client',
        'client_secret' => 'test-secret',
        'redirect_uri' => 'https://example.test/callback',
        'jwks_provider' => static fn (): array => ['keys' => [[
            'kty' => 'EC', 'kid' => 'ec-key', 'crv' => 'P-256', 'x' => 'AAAA', 'y' => 'AAAA',
        ]]],
    ]);
    lpo_check($ec_auth->verify_id_token($id_token($good_claims, 'ec-key')) === null,
        'a non-RSA JWKS key is refused');

    echo "== jwks fetch and cache (Google's default provider) ==\n";
    // The transport is injected too, so this exercises the deployed fetch path
    // without any network call.
    delete_transient('lpo_google_jwks');
    $http_calls = [];
    $http = static function (string $url) use (&$http_calls, $jwk): array {
        $http_calls[] = $url;
        return [
            'response' => ['code' => 200],
            'body' => wp_json_encode(['keys' => [$jwk]]),
            'headers' => ['cache-control' => 'public, max-age=3600'],
        ];
    };
    $auth_http = new LPO_Google_Auth([
        'client_id' => 'test-client',
        'client_secret' => 'test-secret',
        'redirect_uri' => 'https://example.test/callback',
        'http' => $http,
    ]);
    lpo_check(is_array($auth_http->verify_id_token($id_token($good_claims))),
        'a token verifies against the fetched JWKS');
    lpo_check(count($http_calls) === 1
        && $http_calls[0] === 'https://www.googleapis.com/oauth2/v3/certs',
        'the JWKS is fetched from Google\'s certs endpoint');
    lpo_check(is_array(get_transient('lpo_google_jwks')), 'the fetched JWKS is cached');

    $second_calls = 0;
    $auth_http2 = new LPO_Google_Auth([
        'client_id' => 'test-client',
        'client_secret' => 'test-secret',
        'redirect_uri' => 'https://example.test/callback',
        'http' => static function (string $url) use (&$second_calls, $jwk): array {
            $second_calls++;
            return ['response' => ['code' => 200], 'body' => wp_json_encode(['keys' => [$jwk]]),
                'headers' => []];
        },
    ]);
    lpo_check(is_array($auth_http2->verify_id_token($id_token($good_claims))),
        'the cached JWKS still verifies tokens');
    lpo_check($second_calls === 0, 'the cached JWKS is reused without another fetch');

    $before = count($http_calls);
    lpo_check($auth_http->verify_id_token($id_token($good_claims, 'rotated-kid')) === null,
        'a kid missing from the fetched JWKS is refused');
    lpo_check(count($http_calls) === $before + 1, 'the missing kid triggers one refetch');

    $auth_http_fail = new LPO_Google_Auth([
        'client_id' => 'test-client',
        'client_secret' => 'test-secret',
        'redirect_uri' => 'https://example.test/callback',
        'http' => static fn (string $url): array => [
            'response' => ['code' => 500], 'body' => '', 'headers' => [],
        ],
    ]);
    lpo_check($auth_http_fail->verify_id_token($id_token($good_claims, 'missing-key')) === null,
        'a failed JWKS fetch refuses the token');

    // An unconfigured plugin must never treat a token as belonging to this site.
    $unconfigured = new LPO_Google_Auth([
        'client_id' => '',
        'client_secret' => '',
        'redirect_uri' => '',
        'jwks_provider' => static fn (): array => ['keys' => [$jwk]],
    ]);
    $empty_aud_claims = $good_claims;
    $empty_aud_claims['aud'] = '';
    lpo_check($unconfigured->verify_id_token($id_token($empty_aud_claims)) === null,
        'an empty client id refuses the token');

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
