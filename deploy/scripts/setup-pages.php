<?php
/**
 * Idempotently create the bilingual oracle pages.
 *
 * Run: wp eval-file deploy/scripts/setup-pages.php --path=/srv/www/luckplusone
 *
 * Creates /astralcounsel/ (English) and /zh/astralcounsel/ (Chinese), each
 * containing the
 * [lpo_astral_oracle] shortcode. Re-running updates existing pages instead of
 * duplicating them. Prints the two page IDs for verification.
 */

if (!defined('ABSPATH')) {
    fwrite(STDERR, "FAIL: must run inside WordPress (wp eval-file)\n");
    exit(1);
}

$pages = [
    ['slug' => 'astralcounsel', 'title' => 'Astral Counsel', 'locale' => 'en'],
    ['slug' => 'zh/astralcounsel', 'title' => '星象顾问', 'locale' => 'zh'],
];

foreach ($pages as $spec) {
    $existing = get_page_by_path($spec['slug'], OBJECT, 'page');
    $args = [
        'post_type' => 'page',
        'post_status' => 'publish',
        'post_title' => $spec['title'],
        'post_name' => basename($spec['slug']),
        'post_content' => '[lpo_astral_oracle]',
    ];
    if ($existing) {
        $args['ID'] = (int) $existing->ID;
        // A nested slug needs its parent set; wp_update_post handles post_name.
        $id = wp_update_post($args, true);
    } else {
        $parent_id = 0;
        if (str_contains($spec['slug'], '/')) {
            $parent_slug = dirname($spec['slug']);
            $parent = get_page_by_path($parent_slug, OBJECT, 'page');
            if (!$parent) {
                $parent_id = wp_insert_post([
                    'post_type' => 'page', 'post_status' => 'publish',
                    'post_title' => '中文', 'post_name' => 'zh',
                    'post_content' => '',
                ], true);
            } else {
                $parent_id = (int) $parent->ID;
            }
            $args['post_parent'] = $parent_id;
        }
        $id = wp_insert_post($args, true);
    }
    if (is_wp_error($id)) {
        fwrite(STDERR, "FAIL: could not create {$spec['slug']}: " . $id->get_error_message() . "\n");
        exit(1);
    }
    // Tag the page locale so the shortcode renders the right UI language.
    update_post_meta($id, 'lpo_locale', $spec['locale']);
    echo "{$spec['slug']} -> page {$id}\n";
}

echo "SETUP OK\n";
