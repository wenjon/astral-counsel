<?php
/**
 * Task 6.2/6.3 — private astral_note content type.
 *
 * Run: wp eval-file tests/plugin/test-knowledge-notes.php --path=/srv/www/luckplusone
 *
 * zend.assertions=-1 on the host, so this uses an explicit check() function.
 * The note created here is deleted in the finally block.
 */

if (!defined('ABSPATH')) {
    fwrite(STDERR, "FAIL: must run inside WordPress (wp eval-file)\n");
    exit(1);
}

$class = WP_PLUGIN_DIR . '/luckplusone-astral-oracle/includes/class-knowledge-notes.php';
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

$created_post_id = 0;

try {
    echo "== post type registration ==\n";
    LPO_Knowledge_Notes::register_post_type();
    $object = get_post_type_object('astral_note');
    lpo_check($object !== null, 'astral_note post type is registered');
    lpo_check($object !== null && $object->public === false, 'post type is not public');
    lpo_check($object !== null && $object->publicly_queryable === false, 'post type is not publicly queryable');
    lpo_check($object !== null && $object->exclude_from_search === true, 'post type is excluded from search');
    lpo_check($object !== null && $object->show_in_rest === false, 'post type is hidden from REST');

    echo "== private insert ==\n";
    $post_id = wp_insert_post([
        'post_type' => 'astral_note',
        'post_status' => 'private',
        'post_title' => 'Test Knowledge Note',
        'post_content' => 'Hidden body content secret marker 7f3a',
    ], true);
    lpo_check(!is_wp_error($post_id) && $post_id > 0, 'private note can be inserted');
    $created_post_id = is_wp_error($post_id) ? 0 : (int) $post_id;

    echo "== no exposure ==\n";
    // Search must not return the private note.
    $search = new WP_Query(['s' => 'secret marker 7f3a', 'post_type' => 'any', 'posts_per_page' => 10]);
    $found = false;
    foreach ($search->posts as $p) {
        if ((int) $p->ID === $created_post_id) {
            $found = true;
        }
    }
    lpo_check(!$found, 'private note absent from search results');

    // REST must not expose the type.
    $rest = rest_get_server()->get_routes();
    $rest_exposes = false;
    foreach (array_keys($rest) as $route) {
        if (str_contains($route, 'astral_note')) {
            $rest_exposes = true;
        }
    }
    lpo_check(!$rest_exposes, 'astral_note has no public REST route');

    // Public query of the post type must not surface it.
    $public_query = new WP_Query(['post_type' => 'astral_note', 'post_status' => 'publish', 'posts_per_page' => 10]);
    lpo_check(count($public_query->posts) === 0, 'no public astral_note posts are queryable');

    echo "== import helpers ==\n";
    lpo_check(method_exists('LPO_Knowledge_Notes', 'upsert_note'), 'upsert_note helper exists');
    lpo_check(method_exists('LPO_Knowledge_Notes', 'get_visible_notes'), 'get_visible_notes helper exists');
    $id = LPO_Knowledge_Notes::upsert_note([
        'slug' => 'test-note-import',
        'title' => 'Imported Note',
        'excerpt' => 'An excerpt',
        'content' => '<p>Body</p>',
        'sources' => ['https://example.test/a'],
    ]);
    lpo_check(!is_wp_error($id) && $id > 0, 'upsert_note creates a private note');
    $sources = get_post_meta($id, 'lpo_sources', true);
    lpo_check(is_array($sources) && ($sources[0] ?? '') === 'https://example.test/a',
        'upsert stores lpo_sources metadata');
    $visible = LPO_Knowledge_Notes::get_visible_notes();
    lpo_check(is_array($visible), 'get_visible_notes returns an array');
} catch (Throwable $e) {
    echo '  FAIL - unexpected exception: ' . $e->getMessage() . "\n";
    $GLOBALS['lpo_failures']++;
} finally {
    if ($created_post_id > 0) {
        wp_delete_post($created_post_id, true);
    }
    $imported = get_posts([
        'post_type' => 'astral_note', 'name' => 'test-note-import',
        'post_status' => 'private', 'numberposts' => -1,
    ]);
    foreach ($imported as $p) {
        wp_delete_post($p->ID, true);
    }
}

$failures = $GLOBALS['lpo_failures'];
if ($failures > 0) {
    fwrite(STDERR, "FAILED: {$failures} check(s) did not pass\n");
    exit(1);
}
echo "OK\n";
exit(0);
