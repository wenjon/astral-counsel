<?php
/**
 * Plugin Name: LuckPlusOne Astral Oracle
 * Description: Anonymous Western astrology consultation, Google identity, and hidden knowledge notes.
 * Version: 0.1.0
 * Requires PHP: 8.2
 * Text Domain: luckplusone-astral-oracle
 * Domain Path: /languages
 */

defined('ABSPATH') || exit;

define('LPO_PLUGIN_FILE', __FILE__);

require_once __DIR__ . '/includes/class-plugin.php';

register_activation_hook(__FILE__, ['LPO_Astral_Plugin', 'activate']);
register_deactivation_hook(__FILE__, ['LPO_Astral_Plugin', 'deactivate']);

add_action('plugins_loaded', static function (): void {
    LPO_Astral_Plugin::instance()->boot();
});
