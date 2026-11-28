<?php
/**
 * Task 7.1/7.2 — localization and page shell contract.
 *
 * Run: wp eval-file tests/plugin/test-localization.php --path=/srv/www/luckplusone
 *
 * zend.assertions=-1 on the host, so this uses an explicit check() function.
 */

if (!defined('ABSPATH')) {
    fwrite(STDERR, "FAIL: must run inside WordPress (wp eval-file)\n");
    exit(1);
}

$class = WP_PLUGIN_DIR . '/luckplusone-astral-oracle/includes/class-localization.php';
if (!file_exists($class)) {
    fwrite(STDERR, "FAIL (RED): missing {$class}\n");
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

try {
    echo "== locale mapping ==\n";
    lpo_check(LPO_Localization::locale_to_ui('en_US') === 'en', 'en_US maps to en');
    lpo_check(LPO_Localization::locale_to_ui('zh_CN') === 'zh', 'zh_CN maps to zh');
    lpo_check(LPO_Localization::locale_to_ui('fr_FR') === 'en', 'unknown locale falls back to en');

    echo "== shortcode ==\n";
    // The plugin calls register() during boot; do it here since eval-file
    // loads this class directly without booting the plugin.
    LPO_Localization::register();
    lpo_check(shortcode_exists('lpo_astral_oracle'), 'astral oracle shortcode is registered');

    echo "== page shell ==\n";
    $shell = LPO_Localization::page_shell('en');
    lpo_check(str_contains($shell, 'data-locale="en"'), 'shell carries data-locale');
    lpo_check(str_contains($shell, 'luckplusone/astral/v1'), 'shell carries REST base URL');
    lpo_check(str_contains($shell, 'data-nonce='), 'shell carries a REST nonce');
    lpo_check(str_contains($shell, 'chat-input'), 'shell carries chat input');
    lpo_check(str_contains($shell, 'chart-summary'), 'shell carries chart summary region');
    lpo_check(str_contains($shell, 'oracle-message'), 'shell carries oracle message region');
    lpo_check(!str_contains($shell, 'symbolic'), 'default shell leaks no article body');
    lpo_check(!str_contains($shell, 'https://www.'), 'default shell leaks no source URL');

    $shell_zh = LPO_Localization::page_shell('zh');
    lpo_check(str_contains($shell_zh, 'data-locale="zh"'), 'zh shell carries zh locale');
    lpo_check(str_contains($shell_zh, '星象顾问'), 'zh shell has translated title');
    lpo_check(str_contains($shell_zh, '出生日期') || str_contains($shell_zh, '出生'),
        'zh shell has translated field labels');

    echo "== translations ==\n";
    lpo_check(LPO_Localization::has_translation('zh_CN'), 'zh_CN translation catalog exists');
    lpo_check(LPO_Localization::translate('Astral Counsel', 'zh_CN') === '星象顾问',
        'title translates to Chinese');
    lpo_check(LPO_Localization::translate('Begin reading', 'zh_CN') === '开始解读',
        'button translates to Chinese');

    echo "== language switch ==\n";
    $switch = LPO_Localization::language_switch('en');
    lpo_check(str_contains($switch, '/zh/astralcounsel/'), 'en shell links to zh oracle page');
    $switch_zh = LPO_Localization::language_switch('zh');
    lpo_check(str_contains($switch_zh, '/astralcounsel/'), 'zh shell links to en oracle page');
} catch (Throwable $e) {
    echo '  FAIL - unexpected exception: ' . $e->getMessage() . "\n";
    $GLOBALS['lpo_failures']++;
}

$failures = $GLOBALS['lpo_failures'];
if ($failures > 0) {
    fwrite(STDERR, "FAILED: {$failures} check(s) did not pass\n");
    exit(1);
}
echo "OK\n";
exit(0);
