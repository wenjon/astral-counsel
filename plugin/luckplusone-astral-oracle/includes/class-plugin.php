<?php

defined('ABSPATH') || exit;

require_once __DIR__ . '/class-session-repository.php';
require_once __DIR__ . '/class-rest-controller.php';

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
