<?php

defined('ABSPATH') || exit;

/**
 * HTTP glue for the Google identity flow.
 *
 * GET /wp-json/luckplusone/auth/v1/google/start      -> 302 to Google consent
 * GET /wp-json/luckplusone/auth/v1/google/callback   -> code exchange + login
 * GET /wp-json/luckplusone/auth/v1/me                -> safe identity payload
 *
 * The class-level primitives (state/PKCE, ID-token verification, user
 * mapping, session cookie) live in LPO_Google_Auth; this controller only
 * moves the browser between them. The token exchange goes through an
 * injected transport callable so tests never touch the network. Redirect
 * targets are restricted to this site (anti open-redirect), defaulting to
 * the oracle page.
 */
final class LPO_Auth_Controller {

    private const NS = 'luckplusone/auth/v1';
    private const TOKEN_URL = 'https://oauth2.googleapis.com/token';

    private LPO_Google_Auth $auth;
    private string $client_id;
    private string $client_secret;
    private string $redirect_uri;
    /** @var callable (string $url, array $payload): array{status:int, body:array} */
    private $transport;

    /** @param callable|null $transport */
    public function __construct(LPO_Google_Auth $auth, array $config, ?callable $transport = null) {
        $this->auth = $auth;
        $this->client_id = (string) ($config['client_id'] ?? '');
        $this->client_secret = (string) ($config['client_secret'] ?? '');
        $this->redirect_uri = (string) ($config['redirect_uri'] ?? '');
        $this->transport = $transport ?? [$this, 'http_transport'];
    }

    /** Register every auth route. */
    public function register_routes(): void {
        $this->register_me_route();
        $this->register_logout_route();
        $this->register_oauth_routes();
    }

    /**
     * Only the identity probe. Registered on every deploy: with Google
     * unconfigured it still answers so the front-end scripts get a clean
     * logged_in=false instead of a 404.
     */
    public function register_me_route(): void {
        register_rest_route(self::NS, '/me', [
            'methods' => WP_REST_Server::READABLE,
            'callback' => [$this, 'me'],
            'permission_callback' => '__return_true',
        ]);
    }

    /**
     * POST /logout — the signed-in user ends their session. The REST nonce
     * keeps a stray cross-site request from ending someone else's session.
     */
    public function register_logout_route(): void {
        register_rest_route(self::NS, '/logout', [
            'methods' => WP_REST_Server::CREATABLE,
            'callback' => [$this, 'logout'],
            'permission_callback' => '__return_true',
        ]);
    }

    /** End the current session. Anonymous callers are a no-op, not an error. */
    public function logout($request) {
        $params = is_object($request) && method_exists($request, 'get_params')
            ? (array) $request->get_params()
            : (array) $request;

        if (!wp_verify_nonce($params['_wpnonce'] ?? '', 'lpo_auth_logout')) {
            return new WP_Error('invalid_nonce', 'Invalid nonce.');
        }

        if (is_user_logged_in()) {
            wp_logout();
        }

        return rest_ensure_response(['logged_out' => true]);
    }

    /** Only the OAuth round-trip routes. Registered once consent can work. */
    public function register_oauth_routes(): void {
        register_rest_route(self::NS, '/google/start', [
            'methods' => WP_REST_Server::READABLE,
            'callback' => [$this, 'start'],
            'permission_callback' => '__return_true',
        ]);
        register_rest_route(self::NS, '/google/callback', [
            'methods' => WP_REST_Server::READABLE,
            'callback' => [$this, 'callback'],
            'permission_callback' => '__return_true',
        ]);
    }

    /** The only identity data the browser is allowed to see. */
    public function me(WP_REST_Request $request) {
        return new WP_REST_Response($this->auth->me_payload(get_current_user_id()), 200);
    }

    /** Pure part of start(): the Google consent URL for a redirect target. */
    public function build_consent_redirect(string $redirect_to): string {
        $issued = $this->auth->issue_state(['redirect_to' => $this->safe_redirect($redirect_to)]);
        return $this->auth->authorize_url(
            $issued['state'],
            LPO_Google_Auth::code_challenge($issued['code_verifier'])
        );
    }

    /** Send the browser to Google. */
    public function start(WP_REST_Request $request) {
        $url = $this->build_consent_redirect((string) $request->get_param('redirect_to'));
        wp_redirect($url, 302);
        exit;
    }

    /**
     * Pure part of callback(): exchange the code, verify the identity and map
     * it to a local user. Never touches cookies or headers, so it is fully
     * testable with an injected transport.
     *
     * @return array{ok:bool, user_id:int, redirect_to:string}
     */
    public function complete_login(string $code, string $state): array {
        $data = $this->auth->consume_state_data($state);
        if ($data === false) {
            return ['ok' => false, 'user_id' => 0, 'redirect_to' => $this->safe_redirect('')];
        }
        $redirect_to = $this->safe_redirect((string) ($data['redirect_to'] ?? ''));
        $verifier = (string) ($data['code_verifier'] ?? '');

        $response = ($this->transport)(self::TOKEN_URL, [
            'grant_type' => 'authorization_code',
            'code' => $code,
            'client_id' => $this->client_id,
            'client_secret' => $this->client_secret,
            'redirect_uri' => $this->redirect_uri,
            'code_verifier' => $verifier,
        ]);
        $id_token = is_array($response['body'] ?? null)
            ? (string) ($response['body']['id_token'] ?? '')
            : '';
        if ($response['status'] !== 200 || $id_token === '') {
            return ['ok' => false, 'user_id' => 0, 'redirect_to' => $redirect_to];
        }
        $claims = $this->auth->verify_id_token($id_token);
        if ($claims === null) {
            return ['ok' => false, 'user_id' => 0, 'redirect_to' => $redirect_to];
        }
        $user_id = $this->auth->find_or_create_user($claims);
        if ($user_id <= 0) {
            return ['ok' => false, 'user_id' => 0, 'redirect_to' => $redirect_to];
        }
        return ['ok' => true, 'user_id' => $user_id, 'redirect_to' => $redirect_to];
    }

    /** Finish the login: set the WP session cookie and return to the site. */
    public function callback(WP_REST_Request $request) {
        $result = $this->complete_login(
            (string) $request->get_param('code'),
            (string) $request->get_param('state')
        );
        if ($result['ok'] && $result['user_id'] > 0) {
            $this->auth->establish_session($result['user_id']);
        } else {
            $result['redirect_to'] = add_query_arg('lpo_auth', 'failed', $result['redirect_to']);
        }
        wp_redirect($result['redirect_to'], 302);
        exit;
    }

    /** Default transport: the Google token endpoint over wp_remote_post. */
    public function http_transport(string $url, array $payload): array {
        $response = wp_remote_post($url, [
            'timeout' => 15,
            'body' => $payload,
        ]);
        if (is_wp_error($response)) {
            return ['status' => 0, 'body' => []];
        }
        $body = json_decode((string) wp_remote_retrieve_body($response), true);
        return [
            'status' => (int) wp_remote_retrieve_response_code($response),
            'body' => is_array($body) ? $body : [],
        ];
    }

    /**
     * Only same-site redirect targets are honoured; anything else (and any
     * empty value) falls back to the oracle page.
     */
    private function safe_redirect(string $value): string {
        $value = trim($value);
        $home_host = (string) wp_parse_url(home_url(), PHP_URL_HOST);
        $host = $value !== '' ? wp_parse_url($value, PHP_URL_HOST) : null;
        if (is_string($host) && strcasecmp($host, $home_host) === 0) {
            $clean = esc_url_raw($value);
            return $clean !== '' ? $clean : home_url('/astralcounsel/');
        }
        return home_url('/astralcounsel/');
    }
}
