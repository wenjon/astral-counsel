<?php

defined('ABSPATH') || exit;

/**
 * Localization and the oracle page shell.
 *
 * The interface language follows the page locale (en / zh), while the model's
 * reply language follows the user's last message — the two are deliberately
 * independent. The shell carries only static UI text; no article body or
 * source URL is ever rendered by default.
 */
final class LPO_Localization {

    private const TEXT_DOMAIN = 'luckplusone-astral-oracle';

    /** Stable UI strings with their Simplified Chinese equivalents. */
    private const ZH_CATALOG = [
        'Astral Counsel' => '星象顾问',
        'Begin reading' => '开始解读',
        'Birth date' => '出生日期',
        'Birth time' => '出生时间',
        'Birth city' => '出生城市',
        'Calculate chart' => '计算星盘',
        'Continue with Google' => '使用 Google 继续',
        'Reveal My Reading' => '查看我的解读',
        'Full chart' => '完整星盘',
        'Quick reading' => '快速占卜',
        'Your message' => '你的消息',
        'Send' => '发送',
        'Sky Signature' => '天空印记',
        'Current Pattern' => '当前模式',
        'Lessons & Friction' => '课题与阻力',
        'Favorable Timing' => '有利时机',
        'Lucky Practices' => '幸运练习',
        'A Grounded Next Step' => '务实的一步',
        'Retry' => '重试',
        'This session has expired.' => '本次会话已过期。',
    ];

    public static function register(): void {
        add_shortcode('lpo_astral_oracle', [self::class, 'shortcode']);
    }

    /** Shortcode callback: render the shell for the current page locale. */
    public static function shortcode($atts = [], $content = null): string {
        return self::page_shell(self::current_ui_locale());
    }

    /** Map a WordPress locale to a UI language code. */
    public static function locale_to_ui(string $locale): string {
        return str_starts_with($locale, 'zh') ? 'zh' : 'en';
    }

    public static function current_ui_locale(): string {
        // A page explicitly tagged by setup-pages.php wins; otherwise fall back
        // to the request locale (Polylang-aware when Polylang is active).
        $post_id = get_queried_object_id();
        if ($post_id) {
            $tagged = get_post_meta($post_id, 'lpo_locale', true);
            if ($tagged === 'zh' || $tagged === 'en') {
                return (string) $tagged;
            }
        }
        return self::locale_to_ui(function_exists('get_locale') ? (string) get_locale() : 'en_US');
    }

    /** A translation catalog is available when its PO/MO file exists. */
    public static function has_translation(string $locale): bool {
        $dir = dirname(__DIR__) . '/languages/';
        return file_exists($dir . self::TEXT_DOMAIN . '-' . $locale . '.po')
            || file_exists($dir . self::TEXT_DOMAIN . '-' . $locale . '.mo');
    }

    /** Translate a static UI string; the built-in catalog is the fallback. */
    public static function translate(string $text, string $locale): string {
        if (str_starts_with($locale, 'zh')) {
            return self::ZH_CATALOG[$text] ?? $text;
        }
        return $text;
    }

    /** A link to the other language's oracle page. */
    public static function language_switch(string $ui): string {
        if ($ui === 'zh') {
            return '<a class="lpo-lang-switch" href="/astralcounsel/">English</a>';
        }
        return '<a class="lpo-lang-switch" href="/zh/astralcounsel/">中文</a>';
    }

    /**
     * The page shell: static UI only. The JS state machine fills in the chart,
     * chat, and report. No knowledge article body or source URL is present.
     */
    public static function page_shell(string $ui): string {
        $t = static function (string $text) use ($ui): string {
            return esc_html(self::translate($text, $ui === 'zh' ? 'zh_CN' : 'en_US'));
        };
        $rest_base = esc_attr(rest_url('luckplusone/astral/v1'));
        $nonce = esc_attr(wp_create_nonce('lpo_astral_rest'));
        $switch = self::language_switch($ui);

        $html = '<div class="lpo-oracle" data-locale="' . esc_attr($ui) . '"';
        $html .= ' data-rest="' . $rest_base . '" data-nonce="' . $nonce . '">';
        $html .= '<header class="lpo-hero"><h1>' . $t('Astral Counsel') . '</h1>' . $switch . '</header>';
        $html .= '<div class="lpo-status" role="status" aria-live="polite"></div>';
        $html .= '<div class="lpo-grid">';
        $html .= '<form class="lpo-intake" data-testid="intake-form">';
        $html .= '<label>' . $t('Birth date') . '<input type="date" data-testid="birth-date" name="birth_date" required /></label>';
        $html .= '<label>' . $t('Birth time') . '<input type="time" data-testid="birth-time" name="birth_time" /></label>';
        $html .= '<label>' . $t('Birth city') . '<input type="text" data-testid="birth-city" name="birth_city" list="lpo-city-options" autocomplete="off" required />';
        $html .= '<datalist id="lpo-city-options" data-testid="city-candidates"></datalist></label>';
        $html .= '<fieldset><legend>' . $t('Full chart') . '</legend>';
        $html .= '<label><input type="radio" name="mode" value="full" checked /> ' . $t('Full chart') . '</label>';
        $html .= '<label><input type="radio" name="mode" value="quick" /> ' . $t('Quick reading') . '</label>';
        $html .= '</fieldset>';
        $html .= '<button type="submit" data-testid="calculate-chart">' . $t('Calculate chart') . '</button>';
        $html .= '</form>';
        $html .= '<div class="lpo-conversation">';
        $html .= '<section class="lpo-chart" data-testid="chart-summary" hidden></section>';
        $html .= '<section class="lpo-chat"><div data-testid="oracle-message" class="lpo-messages"></div>';
        $html .= '<form class="lpo-chat-form"><label>' . $t('Your message') . '</label>';
        $html .= '<textarea data-testid="chat-input" name="message" rows="2"></textarea>';
        $html .= '<button type="submit" data-testid="send-message">' . $t('Send') . '</button></form>';
        $html .= '<button type="button" data-testid="reveal-reading">' . $t('Reveal My Reading') . '</button></section>';
        $html .= '<section class="lpo-report" data-testid="report" hidden></section>';
        $html .= '</div>'; // .lpo-conversation
        $html .= '</div>'; // .lpo-grid

        // Knowledge mode is opt-in per request. The server only ever ships
        // article bodies when the visitor explicitly asks for them with
        // ?astral_sources=1; the browser then caches the markup in
        // sessionStorage so it survives reloads and language switches without
        // the server having to guess a client-side flag.
        $parameter = isset($_GET['astral_sources']) ? sanitize_key(wp_unslash($_GET['astral_sources'])) : '';
        if ($parameter === '1' && class_exists('LPO_Knowledge_Panel')) {
            ob_start();
            LPO_Knowledge_Panel::render_panel(true);
            $html .= ob_get_clean();
        }

        $html .= '</div>';
        return $html;
    }
}
