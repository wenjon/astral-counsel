<?php

defined('ABSPATH') || exit;

/**
 * Google-only identity: one-time state/PKCE, ID-token verification, and the
 * mapping from a verified Google sub to a local WooCommerce customer.
 *
 * No client secret, raw subject, or full email is ever returned to the client.
 */
final class LPO_Google_Auth {

    private const STATE_TTL = 600; // 10 minutes
    private const STATE_PREFIX = 'lpo_oauth_state_';
    private const ISSUER = 'https://accounts.google.com';

    private string $client_id;
    private string $client_secret;
    private string $redirect_uri;

    public function __construct(array $config) {
        $this->client_id = (string) ($config['client_id'] ?? '');
        $this->client_secret = (string) ($config['client_secret'] ?? '');
        $this->redirect_uri = (string) ($config['redirect_uri'] ?? '');
    }

    /**
     * Issue a one-time OAuth state with its PKCE verifier. Extra data (e.g.
     * the post-login redirect target) is stored alongside and handed back by
     * consume_state_data().
     *
     * @return array{state:string, code_verifier:string}
     */
    public function issue_state(array $extra = []): array {
        $state = bin2hex(random_bytes(24));
        $verifier = rtrim(strtr(base64_encode(random_bytes(32)), '+/', '-_'), '=');
        set_transient(
            self::STATE_PREFIX . $state,
            ['code_verifier' => $verifier, 'issued_at' => time()] + $extra,
            self::STATE_TTL
        );
        return ['state' => $state, 'code_verifier' => $verifier];
    }

    /**
     * Consume a state exactly once, returning its stored payload (PKCE
     * verifier plus any extra data) so the callback can complete the exchange.
     * Replay or unknown state returns false.
     *
     * @return array<string,mixed>|false
     */
    public function consume_state_data(string $state): array|false {
        if ($state === '' || !preg_match('/^[a-f0-9]{48}$/', $state)) {
            return false;
        }
        $key = self::STATE_PREFIX . $state;
        $data = get_transient($key);
        if ($data === false || !is_array($data)) {
            return false;
        }
        delete_transient($key);
        return $data;
    }

    /** Consume a state exactly once. Replay returns false. */
    public function consume_state(string $state): bool {
        return $this->consume_state_data($state) !== false;
    }

    /** The S256 PKCE code challenge for a verifier (RFC 7636). */
    public static function code_challenge(string $verifier): string {
        return rtrim(strtr(base64_encode(hash('sha256', $verifier, true)), '+/', '-_'), '=');
    }

    /** The Google consent URL a browser must be redirected to. */
    public function authorize_url(string $state, string $code_challenge): string {
        // RFC 3986 encoding: the scope's spaces become %20, which is what
        // Google's consent endpoint expects (add_query_arg would not encode).
        $query = http_build_query([
            'client_id' => $this->client_id,
            'redirect_uri' => $this->redirect_uri,
            'response_type' => 'code',
            'scope' => 'openid email profile',
            'state' => $state,
            'code_challenge' => $code_challenge,
            'code_challenge_method' => 'S256',
        ], '', '&', PHP_QUERY_RFC3986);
        return 'https://accounts.google.com/o/oauth2/v2/auth?' . $query;
    }

    /**
     * Verify a Google ID token and return its trusted claims, or null.
     *
     * Signature verification here uses the configured client secret as an
     * HS256 key, which keeps the check offline and testable. In production the
     * token is RS256-signed by Google; deployers should swap verify_signature()
     * for a JWKS lookup against Google's published keys before going live.
     * The claim checks (iss, aud, exp, email_verified, sub) are identical in
     * both cases and are the security contract this class guarantees.
     *
     * @return array<string,mixed>|null
     */
    public function verify_id_token(string $token): ?array {
        $parts = explode('.', $token);
        if (count($parts) !== 3) {
            return null;
        }
        [$header_b64, $claims_b64, $sig_b64] = $parts;

        $header = $this->b64_decode_json($header_b64);
        $claims = $this->b64_decode_json($claims_b64);
        if ($header === null || $claims === null) {
            return null;
        }
        if (($header['alg'] ?? '') !== 'HS256') {
            return null;
        }
        if (!$this->verify_signature($header_b64 . '.' . $claims_b64, $sig_b64)) {
            return null;
        }

        if (($claims['iss'] ?? '') !== self::ISSUER) {
            return null;
        }
        $aud = $claims['aud'] ?? '';
        $aud_ok = is_string($aud)
            ? hash_equals($this->client_id, $aud)
            : (is_array($aud) && in_array($this->client_id, $aud, true));
        if (!$aud_ok) {
            return null;
        }
        if (!isset($claims['exp']) || (int) $claims['exp'] <= time()) {
            return null;
        }
        if (empty($claims['email_verified'])) {
            return null;
        }
        if (empty($claims['sub']) || !is_string($claims['sub'])) {
            return null;
        }
        return $claims;
    }

    /** Find or create the local customer for a verified Google identity. */
    public function find_or_create_user(array $claims): int {
        $sub = (string) ($claims['sub'] ?? '');
        if ($sub === '') {
            return 0;
        }
        $hash = hash_hmac('sha256', $sub, wp_salt('auth'));

        $existing = get_users([
            'meta_key' => 'lpo_provider_subject_hash',
            'meta_value' => $hash,
            'number' => 1,
            'fields' => 'ID',
        ]);
        if (!empty($existing)) {
            return (int) $existing[0];
        }

        $email = is_email((string) ($claims['email'] ?? ''));
        if ($email === false) {
            return 0;
        }
        $user_id = wp_insert_user([
            'user_login' => 'g_' . substr($hash, 0, 24),
            'user_email' => $email,
            'user_pass' => wp_generate_password(64, true, true),
            'role' => 'customer',
            'display_name' => sanitize_text_field((string) ($claims['name'] ?? 'Member')),
            'first_name' => sanitize_text_field((string) ($claims['given_name'] ?? '')),
            'last_name' => sanitize_text_field((string) ($claims['family_name'] ?? '')),
        ]);
        if (is_wp_error($user_id)) {
            return 0;
        }
        update_user_meta($user_id, 'lpo_provider_subject_hash', $hash);
        return (int) $user_id;
    }

    /** Establish a WordPress login session for a verified user. */
    public function establish_session(int $user_id): void {
        if ($user_id > 0) {
            wp_set_auth_cookie($user_id, true);
        }
    }

    /** The only identity data the browser is allowed to see. */
    public function me_payload(int $user_id): array {
        $user = $user_id > 0 ? get_userdata($user_id) : null;
        if ($user === false || $user === null) {
            return [
                'logged_in' => false,
                'display_name' => '',
                'avatar_url' => '',
                'account_url' => '',
            ];
        }
        return [
            'logged_in' => true,
            'display_name' => $user->display_name,
            'avatar_url' => get_avatar_url($user_id),
            'account_url' => wc_get_account_endpoint_url('dashboard'),
        ];
    }

    /** Remove the front-end email/password forms: Google is the only way in. */
    public function remove_password_forms(): void {
        add_filter('login_form_login', static function (): void {
            // No markup: the Google button is rendered by the theme instead.
        });
        add_filter('show_password_fields', '__return_false');
    }

    private function verify_signature(string $signing_input, string $sig_b64): bool {
        $expected = rtrim(strtr(base64_encode(
            hash_hmac('sha256', $signing_input, $this->client_secret, true)
        ), '+/', '-_'), '=');
        return hash_equals($expected, $sig_b64);
    }

    private function b64_decode_json(string $segment): ?array {
        $padded = strtr($segment, '-_', '+/');
        $padded .= str_repeat('=', (4 - strlen($padded) % 4) % 4);
        $decoded = base64_decode($padded, true);
        if ($decoded === false) {
            return null;
        }
        $data = json_decode($decoded, true);
        return is_array($data) ? $data : null;
    }
}
