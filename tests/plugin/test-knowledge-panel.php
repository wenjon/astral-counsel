<?php
/**
 * Task 6.4/6.5 — knowledge panel parameter behavior.
 *
 * Run: wp eval-file tests/plugin/test-knowledge-panel.php --path=/srv/www/luckplusone
 *
 * zend.assertions=-1 on the host, so this uses an explicit check() function.
 * This tests the server-side state resolver and render data. Browser state
 * (sessionStorage, URL parameter, language switching) is covered by the JS
 * module contract and the Playwright spec.
 */

if (!defined('ABSPATH')) {
    fwrite(STDERR, "FAIL: must run inside WordPress (wp eval-file)\n");
    exit(1);
}

$class = WP_PLUGIN_DIR . '/luckplusone-astral-oracle/includes/class-knowledge-notes.php';
$panel = WP_PLUGIN_DIR . '/luckplusone-astral-oracle/includes/class-knowledge-panel.php';
if (!file_exists($panel)) {
    fwrite(STDERR, "FAIL (RED): missing {$panel}\n");
    exit(1);
}
require_once $class;
require_once $panel;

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
    echo "== parameter state ==\n";
    lpo_check(LPO_Knowledge_Panel::resolve_state(null, false) === false,
        'no parameter, no stored state => hidden');
    lpo_check(LPO_Knowledge_Panel::resolve_state('1', false) === true,
        'astral_sources=1 enables knowledge mode');
    lpo_check(LPO_Knowledge_Panel::resolve_state('0', true) === false,
        'astral_sources=0 disables and clears prior state');
    lpo_check(LPO_Knowledge_Panel::resolve_state('yes', false) === false,
        'other parameter values are ignored');
    lpo_check(LPO_Knowledge_Panel::resolve_state('1', true) === true,
        'stored state persists when no parameter overrides');
    lpo_check(LPO_Knowledge_Panel::resolve_state('0', false) === false,
        'astral_sources=0 with no prior state stays hidden');

    echo "== sessionStorage key contract ==\n";
    lpo_check(LPO_Knowledge_Panel::storage_key() === 'lpoAstralSources',
        'sessionStorage key is fixed to lpoAstralSources');

    echo "== default zero leakage ==\n";
    $hidden = LPO_Knowledge_Panel::render_data(false);
    lpo_check(is_array($hidden) && ($hidden['enabled'] ?? true) === false,
        'hidden render data reports disabled');
    lpo_check(($hidden['notes'] ?? ['x']) === [], 'hidden render data carries no notes');
    $hidden_json = wp_json_encode($hidden);
    lpo_check(!str_contains($hidden_json, 'symbolic') && !str_contains($hidden_json, 'https://'),
        'hidden render payload leaks no article text or source URL');

    echo "== enabled render data ==\n";
    $shown = LPO_Knowledge_Panel::render_data(true);
    lpo_check(($shown['enabled'] ?? false) === true, 'enabled render data reports on');
    lpo_check(count($shown['notes'] ?? []) === 6, 'enabled render data carries six notes');
    $first = $shown['notes'][0] ?? [];
    lpo_check(!empty($first['title']) && !empty($first['content']),
        'each note carries title and body');
    lpo_check(count($first['sources'] ?? []) >= 2, 'each note carries at least two sources');
    lpo_check(str_contains(strtolower($first['content']), 'symbolic'),
        'rendered body is the original English article');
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
