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
    private const ISSUERS = ['https://accounts.google.com', 'accounts.google.com'];
    private const JWKS_URL = 'https://www.googleapis.com/oauth2/v3/certs';
    private const JWKS_TRANSIENT = 'lpo_google_jwks';
    private const JWKS_TTL = 3600;      // Google's usual cache max-age is one hour
    private const JWKS_TTL_MAX = 86400; // never hold a key set for longer than a day
    private const CLOCK_LEEWAY = 300;   // tolerated clock skew, in seconds

    private string $client_id;
    private string $client_secret;
    private string $redirect_uri;
    /** @var callable|null returns a JWKS array; replaces the network fetch */
    private $jwks_provider;
    /** @var callable|null returns a wp_remote_get-shaped response; replaces HTTP */
    private $http_provider;
    /** @var array<int,array<string,mixed>> */
    private array $jwks_memory = [];

    public function __construct(array $config) {
        $this->client_id = (string) ($config['client_id'] ?? '');
        $this->client_secret = (string) ($config['client_secret'] ?? '');
        $this->redirect_uri = (string) ($config['redirect_uri'] ?? '');
        $provider = $config['jwks_provider'] ?? null;
        $this->jwks_provider = is_callable($provider) ? $provider : null;
        $transport = $config['http'] ?? null;
        $this->http_provider = is_callable($transport) ? $transport : null;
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
     * The signature is checked the way Google actually signs: RS256 against a
     * key from Google's published JWKS, selected by the token header's kid.
     * HS256 is never accepted, because a token signed with the client secret
     * would let anyone who learns that secret mint an identity; alg=none is
     * refused outright.
     *
     * The JWKS is cached in a transient and refetched at most once when the
     * token names a kid it does not carry, which is what a key rotation looks
     * like. A test can inject the key set through the constructor's
     * `jwks_provider`, so verification stays offline.
     *
     * @return array<string,mixed>|null
     */
    public function verify_id_token(string $token): ?array {
        if ($this->client_id === '') {
            // An unconfigured site cannot name an audience, so it trusts nothing.
            return null;
        }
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
        if (($header['alg'] ?? '') !== 'RS256') {
            return null;
        }
        $kid = $header['kid'] ?? '';
        if (!is_string($kid) || $kid === '') {
            return null;
        }
        $public_pem = $this->signing_key($kid);
        if ($public_pem === null) {
            return null;
        }
        if (!$this->verify_rs256($header_b64 . '.' . $claims_b64, $sig_b64, $public_pem)) {
            return null;
        }

        $issuer = $claims['iss'] ?? '';
        if (!is_string($issuer) || !in_array($issuer, self::ISSUERS, true)) {
            return null;
        }
        $aud = $claims['aud'] ?? '';
        if (is_string($aud)) {
            if (!hash_equals($this->client_id, $aud)) {
                return null;
            }
        } elseif (is_array($aud)) {
            // With several audiences Google also names the intended one in azp.
            if (!in_array($this->client_id, $aud, true)) {
                return null;
            }
            $azp = $claims['azp'] ?? '';
            if (!is_string($azp) || !hash_equals($this->client_id, $azp)) {
                return null;
            }
        } else {
            return null;
        }
        if (!isset($claims['exp']) || !is_numeric($claims['exp']) || (int) $claims['exp'] <= time()) {
            return null;
        }
        if (isset($claims['iat'])) {
            if (!is_numeric($claims['iat'])
                || (int) $claims['iat'] > time() + self::CLOCK_LEEWAY) {
                return null;
            }
        }
        if (!self::is_true_flag($claims['email_verified'] ?? false)) {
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

    /** The RSA public key (PEM) for a kid, refetching the JWKS once on a miss. */
    private function signing_key(string $kid): ?string {
        $public_pem = $this->find_key($this->jwks_keys(false), $kid);
        if ($public_pem !== null) {
            return $public_pem;
        }
        // A kid the cached set does not carry is what a key rotation looks like.
        return $this->find_key($this->jwks_keys(true), $kid);
    }

    /**
     * The cached JWKS key list. Only a rotation forces a refetch.
     *
     * @return array<int,array<string,mixed>>
     */
    private function jwks_keys(bool $force): array {
        if (!$force && $this->jwks_memory !== []) {
            return $this->jwks_memory;
        }
        if ($this->jwks_provider !== null) {
            $keys = self::normalize_jwks(($this->jwks_provider)());
            if ($keys !== []) {
                $this->jwks_memory = $keys;
            }
            return $this->jwks_memory;
        }
        if (!$force) {
            $keys = self::normalize_jwks(get_transient(self::JWKS_TRANSIENT));
            if ($keys !== []) {
                $this->jwks_memory = $keys;
                return $keys;
            }
        }
        $remote = $this->fetch_remote_jwks();
        if ($remote !== null) {
            $keys = self::normalize_jwks($remote['jwks']);
            if ($keys !== []) {
                $this->jwks_memory = $keys;
                set_transient(self::JWKS_TRANSIENT, $keys, $remote['ttl']);
                return $keys;
            }
        }
        // A stale cached set was still signed by Google, so it stays usable.
        return $this->jwks_memory;
    }

    /** @return array{jwks:mixed,ttl:int}|null */
    private function fetch_remote_jwks(): ?array {
        if ($this->http_provider !== null) {
            $response = ($this->http_provider)(self::JWKS_URL);
            if (!is_array($response)) {
                return null;
            }
        } else {
            if (!function_exists('wp_remote_get')) {
                return null;
            }
            $response = wp_remote_get(self::JWKS_URL, ['timeout' => 5]);
            if (is_wp_error($response) || !is_array($response)) {
                return null;
            }
        }
        if ((int) ($response['response']['code'] ?? 0) !== 200) {
            return null;
        }
        $body = $response['body'] ?? '';
        if (!is_string($body) || $body === '') {
            return null;
        }
        $jwks = json_decode($body, true);
        if (!is_array($jwks)) {
            return null;
        }
        $headers = $response['headers'] ?? [];
        $cache_control = is_array($headers) ? (string) ($headers['cache-control'] ?? '') : '';
        return ['jwks' => $jwks, 'ttl' => self::cache_ttl($cache_control)];
    }

    /** Google publishes max-age; keep the value sane either way. */
    private static function cache_ttl(string $cache_control): int {
        if (preg_match('/max-age=(\d+)/i', $cache_control, $matches) === 1) {
            return max(60, min((int) $matches[1], self::JWKS_TTL_MAX));
        }
        return self::JWKS_TTL;
    }

    /**
     * @param array<int,array<string,mixed>> $keys
     */
    private function find_key(array $keys, string $kid): ?string {
        foreach ($keys as $key) {
            if ((string) ($key['kid'] ?? '') !== $kid) {
                continue;
            }
            $public_pem = self::jwk_to_pem($key);
            if ($public_pem !== null) {
                return $public_pem;
            }
        }
        return null;
    }

    /**
     * Accept either the documented {"keys": [...]} object or a bare list.
     *
     * @return array<int,array<string,mixed>>
     */
    private static function normalize_jwks($value): array {
        if (!is_array($value)) {
            return [];
        }
        $list = $value['keys'] ?? $value;
        if (!is_array($list)) {
            return [];
        }
        $keys = [];
        foreach ($list as $key) {
            if (is_array($key)) {
                $keys[] = $key;
            }
        }
        return $keys;
    }

    /** Build a PEM RSA public key from a JWK's modulus and exponent. */
    private static function jwk_to_pem(array $jwk): ?string {
        if ((string) ($jwk['kty'] ?? '') !== 'RSA') {
            return null;
        }
        $modulus = self::b64url_decode((string) ($jwk['n'] ?? ''));
        $exponent = self::b64url_decode((string) ($jwk['e'] ?? ''));
        if ($modulus === null || $exponent === null || $modulus === '' || $exponent === '') {
            return null;
        }
        $rsa_key = self::der_sequence(
            self::der_integer($modulus) . self::der_integer($exponent)
        );
        // AlgorithmIdentifier: SEQUENCE { OID rsaEncryption, NULL }
        $algorithm = self::der_sequence("\x06\x09\x2a\x86\x48\x86\xf7\x0d\x01\x01\x01\x05\x00");
        $subject_public_key = "\x03" . self::der_length(strlen($rsa_key) + 1) . "\x00" . $rsa_key;
        $spki = self::der_sequence($algorithm . $subject_public_key);
        $public_pem = "-----BEGIN PUBLIC KEY-----\n"
            . chunk_split(base64_encode($spki), 64, "\n")
            . "-----END PUBLIC KEY-----\n";
        if (!function_exists('openssl_pkey_get_public')
            || openssl_pkey_get_public($public_pem) === false) {
            return null;
        }
        return $public_pem;
    }

    private static function der_length(int $length): string {
        if ($length < 0x80) {
            return chr($length);
        }
        $bytes = ltrim(pack('N', $length), "\x00");
        return chr(0x80 | strlen($bytes)) . $bytes;
    }

    private static function der_integer(string $bytes): string {
        $bytes = ltrim($bytes, "\x00");
        if ($bytes === '') {
            $bytes = "\x00";
        }
        if ((ord($bytes[0]) & 0x80) === 0x80) {
            $bytes = "\x00" . $bytes;
        }
        return "\x02" . self::der_length(strlen($bytes)) . $bytes;
    }

    private static function der_sequence(string $content): string {
        return "\x30" . self::der_length(strlen($content)) . $content;
    }

    private function verify_rs256(string $signing_input, string $sig_b64, string $public_pem): bool {
        $signature = self::b64url_decode($sig_b64);
        if ($signature === null || $signature === '') {
            return false;
        }
        if (!function_exists('openssl_verify')) {
            return false;
        }
        return openssl_verify($signing_input, $signature, $public_pem, OPENSSL_ALGO_SHA256) === 1;
    }

    private static function b64url_decode(string $value): ?string {
        $padded = strtr($value, '-_', '+/');
        $padded .= str_repeat('=', (4 - strlen($padded) % 4) % 4);
        $decoded = base64_decode($padded, true);
        return $decoded === false ? null : $decoded;
    }

    /** Google sends a boolean; a string "true" is accepted, "false" is not. */
    private static function is_true_flag($flag): bool {
        if (is_bool($flag)) {
            return $flag;
        }
        return is_string($flag) && strtolower($flag) === 'true';
    }

    private function b64_decode_json(string $segment): ?array {
        $decoded = self::b64url_decode($segment);
        if ($decoded === null) {
            return null;
        }
        $data = json_decode($decoded, true);
        return is_array($data) ? $data : null;
    }
}
