<?php

defined('ABSPATH') || exit;

/**
 * Google-only account actions (checkout and comments).
 *
 * Enforcement is configuration-driven: the gate only replaces the checkout
 * and comment login UI with a Google prompt, and only asks the deploy script
 * to disable guest checkout, when BOTH the Google client id and secret are
 * present. A half-configured deploy keeps guest checkout working so a missing
 * OAuth secret can never lock customers out of the shop.
 *
 * The WordPress administrator emergency entry is deliberately untouched.
 */
final class LPO_Commerce_Gate {

    private string $client_id;
    private string $client_secret;

    public function __construct(string $client_id, string $client_secret) {
        $this->client_id = $client_id;
        $this->client_secret = $client_secret;
    }

    /** True only when a complete Google OAuth client is configured. */
    public static function is_configured(string $client_id, string $client_secret): bool {
        return trim($client_id) !== '' && trim($client_secret) !== '';
    }

    public function enabled(): bool {
        return self::is_configured($this->client_id, $this->client_secret);
    }

    /**
     * The WooCommerce/comment options that must be set when the gate is on.
     * Returned as data so a deploy script can apply them and a test can assert
     * them without touching the live database.
     */
    public static function enforced_options(): array {
        return [
            'woocommerce_enable_guest_checkout' => 'no',
            'woocommerce_enable_checkout_login_reminder' => 'yes',
            'comment_registration' => '1',
        ];
    }

    /** A Google-only sign-in prompt, with no local password form. */
    public static function login_prompt(string $ui): string {
        $label = str_starts_with($ui, 'zh') ? '使用 Google 继续' : 'Continue with Google';
        return '<div class="lpo-google-gate" data-testid="google-login-gate">'
            . '<a class="lpo-google-button" href="/wp-json/luckplusone/auth/v1/google/start">'
            . esc_html($label) . '</a></div>';
    }

    /** Register front-end filters. Safe to call with no configuration. */
    public function register(): void {
        // The password field and the register/lost-password links are removed
        // for everyone: those are local-account affordances, not the emergency
        // administrator entry (which is handled by LPO_Admin_Entry).
        add_filter('show_password_fields', '__return_false');
        add_filter('login_form_lostpassword', [$this, 'blank_form']);
        add_filter('login_form_register', [$this, 'blank_form']);

        add_filter('woocommerce_checkout_login_form', [$this, 'replace_checkout_login'], 10, 1);
        add_filter('wc_get_template', [$this, 'swap_account_login'], 10, 2);
        add_filter('comment_form_defaults', [$this, 'replace_comment_login'], 10, 1);
    }

    /** No markup for the removed local forms. */
    public function blank_form(): void {
        // Intentionally empty.
    }

    /** Replace WooCommerce's login/register form on checkout with Google. */
    public function replace_checkout_login($html) {
        if (!$this->enabled()) {
            return $html;
        }
        return self::login_prompt($this->ui_locale());
    }

    /**
     * Point the My Account page's login/register template at the Google-only
     * prompt. Without a complete OAuth client the stock WooCommerce template
     * is kept, so a half-configured deploy never hides the only way in.
     */
    public function swap_account_login($template, $template_name) {
        if (!$this->enabled() || $template_name !== 'myaccount/form-login.php') {
            return $template;
        }
        $replacement = __DIR__ . '/templates/myaccount-google-login.php';
        return file_exists($replacement) ? $replacement : $template;
    }

    /** Replace the comment login link with a Google sign-in prompt. */
    public function replace_comment_login(array $defaults): array {
        if (!$this->enabled()) {
            return $defaults;
        }
        $prompt = self::login_prompt($this->ui_locale());
        $defaults['must_log_in'] = '<p class="comment-must-login">' . $prompt . '</p>';
        $defaults['logged_in_as'] = '';
        $defaults['comment_field'] = $defaults['comment_field'] ?? '';
        return $defaults;
    }

    private function ui_locale(): string {
        return function_exists('get_locale') && str_starts_with((string) get_locale(), 'zh') ? 'zh' : 'en';
    }
}
