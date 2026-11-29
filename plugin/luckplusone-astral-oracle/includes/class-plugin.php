<?php

defined('ABSPATH') || exit;

require_once __DIR__ . '/class-session-repository.php';
require_once __DIR__ . '/class-rest-controller.php';
require_once __DIR__ . '/class-google-auth.php';
require_once __DIR__ . '/class-auth-controller.php';
require_once __DIR__ . '/class-admin-entry.php';
require_once __DIR__ . '/class-commerce-gate.php';
require_once __DIR__ . '/class-knowledge-notes.php';
require_once __DIR__ . '/class-knowledge-panel.php';
require_once __DIR__ . '/class-localization.php';

final class LPO_Astral_Plugin {

    private const CRON_HOOK = 'lpo_purge_expired_sessions';

    private static ?self $instance = null;

    private function __construct() {}

    public static function instance(): self {
        return self::$instance ??= new self();
    }

    /** Activation: create tables and schedule the daily purge. */
    public static function activate(): void {
        $repository = new LPO_Session_Repository($GLOBALS['wpdb']);
        $repository->create_schema();
        self::schedule_purge();
    }

    /** Deactivation: remove the cron schedule (tables are kept). */
    public static function deactivate(): void {
        $timestamp = wp_next_scheduled(self::CRON_HOOK);
        if ($timestamp !== false) {
            wp_unschedule_event($timestamp, self::CRON_HOOK);
        }
    }

    /** Uninstall: drop tables. Wired from the main plugin file on uninstall. */
    public static function uninstall(): void {
        $repository = new LPO_Session_Repository($GLOBALS['wpdb']);
        $repository->drop_schema();
        $timestamp = wp_next_scheduled(self::CRON_HOOK);
        if ($timestamp !== false) {
            wp_unschedule_event($timestamp, self::CRON_HOOK);
        }
    }

    public function boot(): void {
        // Register the handler on every request so a scheduled event always
        // has something to call, even before the plugin is activated.
        add_action(self::CRON_HOOK, [self::class, 'purge_expired']);
        self::schedule_purge();

        $repository = new LPO_Session_Repository($GLOBALS['wpdb']);
        $controller = new LPO_REST_Controller($repository);
        add_action('rest_api_init', [$controller, 'register_routes']);

        $this->boot_identity();

        // Register the private knowledge post type so the 6 imported notes are
        // addressable by the panel. Bodies never appear in public responses.
        add_action('init', [LPO_Knowledge_Notes::class, 'register_post_type']);
        add_action('wp_enqueue_scripts', [$this, 'enqueue_knowledge_script']);

        LPO_Localization::register();
        add_action('wp_enqueue_scripts', [$this, 'enqueue_oracle_assets']);

        // The site-wide WooCommerce coming-soon mode must not blank the oracle
        // pages. Exclude only those pages; the rest of the store stays as-is.
        add_filter('woocommerce_coming_soon_exclude', [$this, 'exclude_oracle_from_coming_soon']);
    }

    /** Let the oracle pages render even while the store is in coming-soon mode. */
    public function exclude_oracle_from_coming_soon(bool $excluded): bool {
        if ($excluded) {
            return true;
        }
        $post_id = get_queried_object_id();
        if ($post_id && get_post_meta($post_id, 'lpo_locale', true) !== '') {
            return true;
        }
        return false;
    }

    /** Load the oracle front-end assets (enqueued when the shortcode is used). */
    public function enqueue_oracle_assets(): void {
        if (!is_singular() || !has_shortcode(get_post_field('post_content', get_queried_object_id()), 'lpo_astral_oracle')) {
            return;
        }
        wp_enqueue_style(
            'lpo-oracle',
            plugins_url('assets/css/oracle.css', LPO_PLUGIN_FILE),
            [],
            '0.2.0'
        );
        wp_enqueue_script(
            'lpo-oracle',
            plugins_url('assets/js/oracle.js', LPO_PLUGIN_FILE),
            [],
            '0.2.0',
            true
        );
        wp_set_script_translations('lpo-oracle', 'luckplusone-astral-oracle', dirname(LPO_PLUGIN_FILE) . '/languages');
    }

    /** Load the browser-side session state helper on the front end. */
    public function enqueue_knowledge_script(): void {
        wp_register_script(
            'lpo-knowledge-mode',
            plugins_url('assets/js/knowledge-mode.js', LPO_PLUGIN_FILE),
            [],
            '0.2.0',
            true
        );
        wp_enqueue_script('lpo-knowledge-mode');
    }

    /**
     * Wire identity features only when their protected config is present.
     * With no admin token the default login stays visible, so a half-configured
     * deploy can never lock the site administrator out.
     */
    private function boot_identity(): void {
        $client_id = $this->config('google_client_id');
        $client_secret = $this->config('google_client_secret');

        // The identity probe is always available; the OAuth round-trip and the
        // Google-only shop forms only activate with a complete client, so a
        // half-configured deploy keeps the stock behaviour instead of breaking
        // sign-in for everyone.
        $auth = new LPO_Google_Auth([
            'client_id' => $client_id,
            'client_secret' => $client_secret,
            'redirect_uri' => home_url('/wp-json/luckplusone/auth/v1/google/callback'),
        ]);
        $auth_controller = new LPO_Auth_Controller($auth, [
            'client_id' => $client_id,
            'client_secret' => $client_secret,
            'redirect_uri' => home_url('/wp-json/luckplusone/auth/v1/google/callback'),
        ]);
        add_action('rest_api_init', [$auth_controller, 'register_me_route']);

        if ($client_id !== '' && $client_secret !== '') {
            $auth->remove_password_forms();
            add_action('rest_api_init', [$auth_controller, 'register_oauth_routes']);

            // Only with a complete OAuth client does the shop switch to
            // Google-only checkout and comments; the gate is inert otherwise.
            $gate = new LPO_Commerce_Gate($client_id, $client_secret);
            $gate->register();
        }

        $admin_token = $this->config('admin_entry_token');
        if ($admin_token !== '') {
            $entry = new LPO_Admin_Entry($admin_token);
            add_action('login_init', [$entry, 'intercept_default_login']);
            add_filter('robots_txt', [$entry, 'filter_robots']);
        }
    }

    /** Read a protected setting: a defined constant wins over a WP option. */
    private function config(string $key): string {
        $const = 'LPO_' . strtoupper($key);
        if (defined($const)) {
            $value = constant($const);
            return is_string($value) ? $value : '';
        }
        $value = get_option($key, '');
        return is_string($value) ? $value : '';
    }

    private static function schedule_purge(): void {
        if (wp_next_scheduled(self::CRON_HOOK) === false) {
            wp_schedule_event(time(), 'daily', self::CRON_HOOK);
        }
    }

    /** WP-Cron callback: purge sessions older than 24 hours. */
    public static function purge_expired(): void {
        $repository = new LPO_Session_Repository($GLOBALS['wpdb']);
        $repository->purge_expired();
    }
}
