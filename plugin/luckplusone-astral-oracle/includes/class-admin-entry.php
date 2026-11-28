<?php

defined('ABSPATH') || exit;

/**
 * Private emergency admin entry.
 *
 * The default login path returns a generic 404. A secret path, generated at
 * deploy time and stored in protected config, is the only way in. Failures are
 * rate limited per IP; robots.txt, sitemaps, and front-end output never carry
 * the secret token.
 */
final class LPO_Admin_Entry {

    private const NONCE_ACTION = 'lpo_admin_entry';
    private const RATE_PREFIX = 'lpo_admin_fail_';
    private const RATE_WINDOW = 900; // 15 minutes
    private const RATE_LIMIT = 5;
    private const SECRET_PATH_PREFIX = '/ops/';

    private string $token;

    public function __construct(string $entry_token) {
        $this->token = $entry_token;
    }

    /** Only the exact secret path is a valid entry. */
    public function is_valid_path(string $path): bool {
        if ($this->token === '') {
            return false;
        }
        $path = '/' . ltrim($path, '/');
        return hash_equals(
            self::SECRET_PATH_PREFIX . $this->token,
            rtrim($path, '/')
        );
    }

    /** Intercept the default login flow with a generic 404. */
    public function intercept_default_login(): void {
        if ($this->token === '') {
            return;
        }
        $path = parse_url($_SERVER['REQUEST_URI'] ?? '', PHP_URL_PATH);
        $path = is_string($path) ? $path : '';
        // The secret path is the sole exception; everything else in the login
        // family is hidden behind the same 404.
        if ($this->is_valid_path($path)) {
            return;
        }
        if (in_array($path, ['/wp-login.php', '/wp-admin/', '/wp-admin'], true)) {
            if (!is_user_logged_in()) {
                $this->send_not_found();
            }
        }
    }

    /** Return the secret path nowhere that crawlers or browsers can read. */
    public function filter_robots(string $text): string {
        // The token is never written into robots.txt at all, so nothing to add.
        return $text;
    }

    public function is_rate_limited(string $ip): int|bool {
        $count = (int) get_transient(self::RATE_PREFIX . md5($ip));
        return $count >= self::RATE_LIMIT;
    }

    public function record_failure(string $ip): void {
        $key = self::RATE_PREFIX . md5($ip);
        $count = (int) get_transient($key);
        set_transient($key, $count + 1, self::RATE_WINDOW);
    }

    public function clear_rate_state(string $ip): void {
        delete_transient(self::RATE_PREFIX . md5($ip));
    }

    public function verify_submission_nonce(string $nonce): bool {
        return wp_verify_nonce($nonce, self::NONCE_ACTION) !== false;
    }

    /**
     * Authenticate a submitted username/password and establish an admin cookie.
     *
     * @return int|WP_Error The user id on success, WP_Error on failure.
     */
    public function authenticate(string $username, string $password, string $nonce, string $ip) {
        if ($this->is_rate_limited($ip)) {
            $this->send_not_found();
        }
        if (!$this->verify_submission_nonce($nonce)) {
            return new WP_Error('invalid_nonce', 'Invalid nonce.');
        }
        $user = wp_authenticate_username_password(null, $username, $password);
        if (is_wp_error($user)) {
            $this->record_failure($ip);
            return $user;
        }
        if (!user_can($user, 'manage_options')) {
            $this->record_failure($ip);
            return new WP_Error('forbidden', 'Not an administrator.');
        }
        wp_set_auth_cookie($user->ID, true, true);
        return (int) $user->ID;
    }

    /** Render the standalone username/password form for the secret path. */
    public function render_form(): void {
        $nonce = wp_create_nonce(self::NONCE_ACTION);
        echo '<form method="post" action="">';
        echo '<input type="hidden" name="lpo_admin_nonce" value="' . esc_attr($nonce) . '" />';
        echo '<input type="text" name="lpo_admin_user" autocomplete="username" required />';
        echo '<input type="password" name="lpo_admin_pass" autocomplete="current-password" required />';
        echo '<button type="submit">Sign in</button>';
        echo '</form>';
    }

    private function send_not_found(): void {
        if (!headers_sent()) {
            status_header(404);
            nocache_headers();
        }
        wp_die('Not found', 'Not found', ['response' => 404]);
    }
}
