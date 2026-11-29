<?php
/**
 * Google-only replacement for WooCommerce's My Account login/register form.
 *
 * Rendered in place of myaccount/form-login.php by LPO_Commerce_Gate only
 * when a complete Google OAuth client is configured. There is deliberately
 * no email/password form and no registration form: Google is the only
 * front-end way in, while the WordPress administrator keeps the separate
 * emergency entry handled by LPO_Admin_Entry.
 */

defined('ABSPATH') || exit;

$ui = function_exists('get_locale') && str_starts_with((string) get_locale(), 'zh') ? 'zh' : 'en';
?>
<div class="lpo-account-login lpo-account-login-google">
	<h2><?php echo esc_html($ui === 'zh' ? '登录' : 'Sign in'); ?></h2>
	<p><?php echo esc_html($ui === 'zh'
		? '本站使用 Google 账号登录，登录后即可查看订单与占卜记录。'
		: 'This site signs you in with your Google account. Sign in to see your orders and readings.'); ?></p>
	<?php
	// phpcs:ignore WordPress.Security.EscapeOutput -- login_prompt escapes its own content.
	echo LPO_Commerce_Gate::login_prompt($ui);
	?>
</div>
