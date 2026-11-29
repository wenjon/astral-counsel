<?php
/**
 * Task 9 — guest checkout and anonymous comments require Google login.
 *
 * Run on the Oracle host with:
 *   wp eval-file tests/plugin/test-commerce-gate.php --path=/srv/www/luckplusone
 *
 * The gate is configuration-driven: it only enforces Google-only checkout and
 * comments when a Google OAuth client id AND secret are configured. A
 * half-configured deploy must never lock customers out by disabling guest
 * checkout with no working sign-in. The logic is pure so it is testable with
 * no WooCommerce page render.
 *
 * zend.assertions=-1 on the host, so this uses an explicit check() function.
 */

if (!defined('ABSPATH')) {
    fwrite(STDERR, "FAIL: must run inside WordPress (wp eval-file)\n");
    exit(1);
}

$class = WP_PLUGIN_DIR . '/luckplusone-astral-oracle/includes/class-commerce-gate.php';
if (!file_exists($class)) {
    fwrite(STDERR, "FAIL (RED): missing class-commerce-gate.php\n");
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

echo "== configuration gate ==\n";
lpo_check(method_exists('LPO_Commerce_Gate', 'is_configured'), 'gate exposes is_configured()');
lpo_check(LPO_Commerce_Gate::is_configured('', '') === false, 'no credentials -> not configured');
lpo_check(LPO_Commerce_Gate::is_configured('id', '') === false, 'half config -> not configured');
lpo_check(LPO_Commerce_Gate::is_configured('', 'secret') === false, 'half config (secret only) -> not configured');
lpo_check(LPO_Commerce_Gate::is_configured('id', 'secret') === true, 'full config -> configured');

echo "== options to enforce ==\n";
$opts = LPO_Commerce_Gate::enforced_options();
lpo_check(isset($opts['woocommerce_enable_guest_checkout']) && $opts['woocommerce_enable_guest_checkout'] === 'no',
    'guest checkout disabled');
lpo_check(isset($opts['comment_registration']) && (string) $opts['comment_registration'] === '1',
    'comment registration required');

echo "== login prompt markup ==\n";
$prompt = LPO_Commerce_Gate::login_prompt('en');
lpo_check(str_contains($prompt, 'Continue with Google'), 'English prompt has Google button');
lpo_check(!str_contains($prompt, 'type="password"'), 'English prompt has no password field');
$prompt_zh = LPO_Commerce_Gate::login_prompt('zh');
lpo_check(str_contains($prompt_zh, 'Google'), 'Chinese prompt mentions Google');
lpo_check(!str_contains($prompt_zh, 'type="password"'), 'Chinese prompt has no password field');

echo "== registration hooks ==\n";
lpo_check(method_exists('LPO_Commerce_Gate', 'register'), 'gate exposes register()');
$g = new LPO_Commerce_Gate('', '');
$g->register();
lpo_check(has_filter('show_password_fields') !== false, 'password fields filter registered');
lpo_check(has_filter('woocommerce_checkout_login_form') !== false, 'checkout login form filter registered');
lpo_check(has_filter('wc_get_template') !== false, 'my-account template filter registered');
lpo_check(has_filter('comment_form_defaults') !== false, 'comment form filter registered');

echo "== my-account login template ==\n";
$template_file = WP_PLUGIN_DIR . '/luckplusone-astral-oracle/includes/templates/myaccount-google-login.php';
lpo_check(file_exists($template_file), 'google my-account login template exists');
$gate_on = new LPO_Commerce_Gate('id', 'secret');
$swapped = $gate_on->swap_account_login('/srv/www/.../form-login.php', 'myaccount/form-login.php');
lpo_check(str_ends_with((string) $swapped, 'templates/myaccount-google-login.php'),
    'configured gate swaps the my-account login template');
$kept = $gate_on->swap_account_login('/srv/www/.../dashboard.php', 'myaccount/dashboard.php');
lpo_check($kept === '/srv/www/.../dashboard.php', 'non-login templates are untouched');
$template_html = (string) file_get_contents($template_file);
lpo_check(str_contains($template_html, 'login_prompt'), 'template renders the google login prompt');
lpo_check(!str_contains($template_html, 'type="password"'), 'template has no password field');
$gate_off = new LPO_Commerce_Gate('', '');
lpo_check($gate_off->swap_account_login('/original/form-login.php', 'myaccount/form-login.php') === '/original/form-login.php',
    'unconfigured gate keeps the stock WooCommerce form');

$failures = $GLOBALS['lpo_failures'];
if ($failures > 0) {
    fwrite(STDERR, "FAILED: {$failures} check(s) did not pass\n");
    exit(1);
}
echo "OK\n";
exit(0);
