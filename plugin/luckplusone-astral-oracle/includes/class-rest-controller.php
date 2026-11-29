<?php

defined('ABSPATH') || exit;

/**
 * Anonymous astral REST controller.
 *
 * All FastAPI traffic goes through an injected transport callable with the
 * signature (string $url, array $payload): array{status:int, body:array}.
 * The default transport uses wp_remote_post; tests inject a canned transport
 * so no network or model call is ever made.
 */
final class LPO_REST_Controller {

    private const NS = 'luckplusone/astral/v1';
    private const NONCE_ACTION = 'lpo_astral_rest';
    private const MAX_BODY_BYTES = 16 * 1024;
    private const MAX_CITY_CHARS = 100;
    private const MIN_CITY_CHARS = 2;
    private const MAX_MESSAGE_CHARS = 1200;
    private const IP_SESSION_LIMIT = 6;
    private const IP_WINDOW_SECONDS = 3600;

    private LPO_Session_Repository $repository;
    /** @var callable */
    private $transport;

    public function __construct(LPO_Session_Repository $repository, ?callable $transport = null) {
        $this->repository = $repository;
        $this->transport = $transport ?? [$this, 'http_transport'];
    }

    /** Register every anonymous REST route. */
    public function register_routes(): void {
        register_rest_route(self::NS, '/places', [
            'methods' => WP_REST_Server::CREATABLE,
            'callback' => [$this, 'get_places'],
            'permission_callback' => [$this, 'verify_nonce'],
        ]);
        register_rest_route(self::NS, '/sessions', [
            'methods' => WP_REST_Server::CREATABLE,
            'callback' => [$this, 'create_session'],
            'permission_callback' => [$this, 'verify_nonce'],
        ]);
        register_rest_route(self::NS, '/sessions/(?P<token>[a-f0-9]{64})', [
            'methods' => WP_REST_Server::READABLE,
            'callback' => [$this, 'resume_session'],
            'permission_callback' => [$this, 'verify_nonce'],
        ]);
        register_rest_route(self::NS, '/sessions/(?P<token>[a-f0-9]{64})/messages', [
            'methods' => WP_REST_Server::CREATABLE,
            'callback' => [$this, 'post_message_route'],
            'permission_callback' => [$this, 'verify_nonce'],
        ]);
        register_rest_route(self::NS, '/sessions/(?P<token>[a-f0-9]{64})/reading', [
            'methods' => WP_REST_Server::CREATABLE,
            'callback' => [$this, 'get_reading_route'],
            'permission_callback' => [$this, 'verify_nonce'],
        ]);
        register_rest_route(self::NS, '/sessions/(?P<token>[a-f0-9]{64})/associate', [
            'methods' => WP_REST_Server::CREATABLE,
            'callback' => [$this, 'associate_session'],
            'permission_callback' => [$this, 'verify_nonce_and_login'],
        ]);
    }

    /** REST permission callback: the nonce travels in the X-WP-Nonce header. */
    public function verify_nonce(WP_REST_Request $request) {
        $nonce = $request->get_header('X-WP-Nonce') ?: $request->get_param('nonce');
        if (!is_string($nonce) || wp_verify_nonce($nonce, self::NONCE_ACTION) === false) {
            return new WP_Error('rest_forbidden', 'Invalid request nonce.', ['status' => 403]);
        }
        return true;
    }

    /** Permission callback for the associate route: nonce plus a signed-in user. */
    public function verify_nonce_and_login(WP_REST_Request $request) {
        $nonce_check = $this->verify_nonce($request);
        if ($nonce_check !== true) {
            return $nonce_check;
        }
        if (!is_user_logged_in()) {
            return new WP_Error('login_required', 'Sign in first.', ['status' => 401]);
        }
        return true;
    }

    /**
     * Bind an anonymous session (created before sign-in) to the currently
     * signed-in WordPress user so the reading survives on their account.
     */
    public function associate_session(WP_REST_Request $request) {
        $token = (string) $request->get_param('token');
        if (!$this->repository->associate_user($token, get_current_user_id())) {
            return new WP_Error('session_expired', 'This session has expired.', ['status' => 410]);
        }
        return new WP_REST_Response(['associated' => true], 200);
    }

    /** Proxy city lookup to FastAPI /geocode. */
    public function get_places(WP_REST_Request $request) {
        $query = $this->clean_string($request->get_param('query'));
        if (mb_strlen($query, 'UTF-8') < self::MIN_CITY_CHARS
            || mb_strlen($query, 'UTF-8') > self::MAX_CITY_CHARS) {
            return new WP_Error('invalid_city', 'City must be 2 to 100 characters.', ['status' => 400]);
        }
        $response = $this->call('/geocode', ['query' => $query]);
        if ($response['status'] !== 200 || !is_array($response['body'])) {
            return $this->upstream_error($response);
        }
        return new WP_REST_Response($response['body'], 200);
    }

    /** Begin a session: resolve city, compute chart, store it, open the dialogue. */
    public function create_session(WP_REST_Request $request) {
        if (!$this->body_within_limit($request)) {
            return new WP_Error('request_too_large', 'Request body exceeds 16 KB.', ['status' => 413]);
        }
        $mode = $this->clean_string($request->get_param('mode'));
        $locale = $this->clean_string($request->get_param('locale'));
        $birth_date = $this->clean_string($request->get_param('birth_date'));
        $birth_time = $this->clean_string($request->get_param('birth_time'));
        $city = $this->clean_string($request->get_param('birth_city'));

        if (!in_array($mode, ['full', 'quick'], true)) {
            return new WP_Error('invalid_mode', 'Mode must be full or quick.', ['status' => 400]);
        }
        if (!preg_match('/^\d{4}-\d{2}-\d{2}$/', $birth_date)) {
            return new WP_Error('invalid_birth_date', 'A valid birth date is required.', ['status' => 400]);
        }
        if ($mode === 'full' && $birth_time === '') {
            return new WP_Error('birth_time_required', 'Full mode requires a birth time.', ['status' => 400]);
        }
        if (mb_strlen($city, 'UTF-8') < self::MIN_CITY_CHARS
            || mb_strlen($city, 'UTF-8') > self::MAX_CITY_CHARS) {
            return new WP_Error('invalid_city', 'City must be 2 to 100 characters.', ['status' => 400]);
        }

        $ip = $this->client_ip();
        if ($this->repository->count_recent($ip, self::IP_WINDOW_SECONDS) >= self::IP_SESSION_LIMIT) {
            return new WP_Error('rate_limited', 'Too many sessions. Try again later.', ['status' => 429]);
        }

        $geo = $this->call('/geocode', ['query' => $city]);
        if ($geo['status'] !== 200 || !is_array($geo['body']) || count($geo['body']) === 0) {
            return new WP_Error('city_not_found', 'That city could not be resolved.', ['status' => 422]);
        }
        // A geocode response is a list of candidates; take the first one by
        // value so a keyed body cannot produce an undefined-offset warning.
        $place = reset($geo['body']);
        if (!is_array($place)) {
            return new WP_Error('city_not_found', 'That city could not be resolved.', ['status' => 422]);
        }
        $chart_payload = [
            'mode' => $mode,
            'birth_date' => $birth_date,
            'birth_time' => $mode === 'full' ? $birth_time : null,
            'latitude' => $place['latitude'] ?? null,
            'longitude' => $place['longitude'] ?? null,
            'timezone' => $place['timezone'] ?? '',
        ];
        $chart_response = $this->call('/chart', $chart_payload);
        if ($chart_response['status'] !== 200 || !is_array($chart_response['body'])) {
            return $this->upstream_error($chart_response);
        }
        $chart = $chart_response['body'];

        $created = $this->repository->create([
            'mode' => $mode,
            'locale' => $locale,
            'chart' => $chart,
            'history' => [],
            'ip' => $ip,
            // A signed-in WordPress user owns their session from the start;
            // anonymous visitors stay unbound (user_id NULL) until they sign
            // in and the browser replays the associate call.
            'user_id' => function_exists('get_current_user_id') ? get_current_user_id() : 0,
        ]);
        if (empty($created['token'])) {
            return new WP_Error('db_error', 'Could not start the session.', ['status' => 500]);
        }

        $opening = $this->call('/chat', [
            'chart' => $chart,
            'history' => [],
            'messages' => [['role' => 'user', 'content' => 'Please begin the consultation.']],
        ]);
        $opening_text = ($opening['status'] === 200 && is_array($opening['body']))
            ? (string) ($opening['body']['content'] ?? '')
            : '';

        return new WP_REST_Response([
            'session_token' => $created['token'],
            'chart' => $chart,
            'opening_message' => $opening_text,
        ], 200);
    }

    /**
     * Rebuild a session after a page reload: the browser keeps only the token,
     * so return the stored chart, history and turn count without any model or
     * network call. An unknown token is reported as expired.
     */
    public function resume_session(WP_REST_Request $request) {
        $token = (string) $request->get_param('token');
        $session = $this->repository->find_by_token($token);
        if ($session === null) {
            return new WP_Error('session_expired', 'This session has expired.', ['status' => 410]);
        }
        $chart = json_decode((string) $session->chart_json, true);
        $history = json_decode((string) $session->history_json, true);
        return new WP_REST_Response([
            'chart' => is_array($chart) ? $chart : [],
            'messages' => is_array($history) ? $history : [],
            'turn_count' => (int) $session->turn_count,
        ], 200);
    }

    /** Route wrapper that extracts the token from the URL. */
    public function post_message_route(WP_REST_Request $request) {
        return $this->post_message((string) $request->get_param('token'), $request);
    }

    /** Send one user message and return the model reply. */
    public function post_message(string $token, WP_REST_Request $request) {
        if (!$this->body_within_limit($request)) {
            return new WP_Error('request_too_large', 'Request body exceeds 16 KB.', ['status' => 413]);
        }
        $session = $this->repository->find_by_token($token);
        if ($session === null) {
            return new WP_Error('session_expired', 'This session has expired.', ['status' => 410]);
        }
        $message = $this->clean_string($request->get_param('message'));
        $length = mb_strlen($message, 'UTF-8');
        if ($length < 1 || $length > self::MAX_MESSAGE_CHARS) {
            return new WP_Error('invalid_message', 'Message must be 1 to 1200 characters.', ['status' => 400]);
        }

        $chart = json_decode((string) $session->chart_json, true);
        $history = json_decode((string) $session->history_json, true);
        if (!is_array($chart)) {
            $chart = [];
        }
        if (!is_array($history)) {
            $history = [];
        }
        $reply = $this->call('/chat', [
            'chart' => $chart,
            'history' => $history,
            'messages' => [['role' => 'user', 'content' => $message]],
        ]);
        if ($reply['status'] !== 200 || !is_array($reply['body'])) {
            return $this->upstream_error($reply);
        }
        $content = (string) ($reply['body']['content'] ?? '');

        $appended = $this->repository->append_message($session, $message, $content);
        if (is_wp_error($appended)) {
            return $appended;
        }
        return new WP_REST_Response(['content' => $content, 'turn_count' => (int) $appended], 200);
    }

    /** Route wrapper that extracts the token from the URL. */
    public function get_reading_route(WP_REST_Request $request) {
        return $this->get_reading((string) $request->get_param('token'), $request);
    }

    /** Produce the final six-block report. */
    public function get_reading(string $token, WP_REST_Request $request) {
        $session = $this->repository->find_by_token($token);
        if ($session === null) {
            return new WP_Error('session_expired', 'This session has expired.', ['status' => 410]);
        }
        $chart = json_decode((string) $session->chart_json, true);
        $history = json_decode((string) $session->history_json, true);
        if (!is_array($chart)) {
            $chart = [];
        }
        if (!is_array($history)) {
            $history = [];
        }
        $response = $this->call('/reading', [
            'chart' => $chart,
            'history' => $history,
            'messages' => [],
        ]);
        if ($response['status'] !== 200 || !is_array($response['body'])) {
            return $this->upstream_error($response);
        }
        $report = $response['body'];
        $this->repository->save_report($session, wp_json_encode($report));
        return new WP_REST_Response($report, 200);
    }

    /** Default transport: a bounded wp_remote_post. */
    private function http_transport(string $url, array $payload): array {
        $response = wp_remote_post($url, [
            'headers' => ['Content-Type' => 'application/json'],
            'body' => wp_json_encode($payload),
            'timeout' => 30,
        ]);
        if (is_wp_error($response)) {
            return ['status' => 502, 'body' => ['code' => 'service_unavailable']];
        }
        $status = (int) wp_remote_retrieve_response_code($response);
        $body = json_decode(wp_remote_retrieve_body($response), true);
        return ['status' => $status, 'body' => is_array($body) ? $body : []];
    }

    /** Call the FastAPI service at /path with a JSON payload. */
    private function call(string $path, array $payload): array {
        $base = $this->service_url();
        $result = call_user_func($this->transport, rtrim($base, '/') . $path, $payload);
        return is_array($result) ? $result : ['status' => 502, 'body' => []];
    }

    private function service_url(): string {
        $url = defined('LPO_ASTRAL_SERVICE_URL')
            ? constant('LPO_ASTRAL_SERVICE_URL')
            : get_option('astral_service_url', 'http://127.0.0.1:8765');
        return is_string($url) && $url !== '' ? $url : 'http://127.0.0.1:8765';
    }

    private function upstream_error(array $response): WP_Error {
        $body = is_array($response['body'] ?? null) ? $response['body'] : [];
        $code = is_string($body['code'] ?? null) ? $body['code'] : 'service_error';
        return new WP_Error($code, 'The astrology service is unavailable.', ['status' => 502]);
    }

    private function body_within_limit(WP_REST_Request $request): bool {
        $body = $request->get_body();
        return !is_string($body) || strlen($body) <= self::MAX_BODY_BYTES;
    }

    private function clean_string($value): string {
        return is_string($value) ? trim($value) : '';
    }

    private function client_ip(): string {
        $ip = $_SERVER['REMOTE_ADDR'] ?? '';
        return is_string($ip) ? $ip : '';
    }
}
