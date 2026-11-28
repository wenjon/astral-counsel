<?php

defined('ABSPATH') || exit;

/**
 * Private knowledge notes.
 *
 * astral_note is a non-public post type: no search, no RSS, no sitemap, no
 * REST route, and no public query. Content is only rendered by the explicit
 * knowledge panel (Task 6.5) for a session that opted in with astral_sources=1.
 */
final class LPO_Knowledge_Notes {

    public static function register_post_type(): void {
        if (post_type_exists('astral_note')) {
            return;
        }
        register_post_type('astral_note', [
            'labels' => [
                'name' => 'Astral Notes',
                'singular_name' => 'Astral Note',
            ],
            'public' => false,
            'publicly_queryable' => false,
            'exclude_from_search' => true,
            'show_in_rest' => false,
            'show_ui' => true,
            'show_in_nav_menus' => false,
            'show_in_menu' => true,
            'has_archive' => false,
            'rewrite' => false,
            'supports' => ['title', 'editor', 'excerpt'],
        ]);
    }

    /** Create or update a private note from an imported JSON payload. */
    public static function upsert_note(array $data): int|WP_Error {
        $slug = sanitize_title((string) ($data['slug'] ?? ''));
        if ($slug === '') {
            return new WP_Error('invalid_slug', 'A note needs a slug.');
        }
        $existing = get_posts([
            'post_type' => 'astral_note',
            'name' => $slug,
            'post_status' => 'private',
            'numberposts' => 1,
            'fields' => 'ids',
        ]);
        $args = [
            'post_type' => 'astral_note',
            'post_status' => 'private',
            'post_title' => sanitize_text_field((string) ($data['title'] ?? '')),
            'post_excerpt' => sanitize_text_field((string) ($data['excerpt'] ?? '')),
            'post_content' => wp_kses_post((string) ($data['content'] ?? '')),
            'post_name' => $slug,
        ];
        if (!empty($existing)) {
            $args['ID'] = (int) $existing[0];
        }
        $post_id = wp_insert_post($args, true);
        if (is_wp_error($post_id)) {
            return $post_id;
        }
        $sources = isset($data['sources']) && is_array($data['sources'])
            ? array_values(array_filter(array_map('strval', $data['sources']), 'strlen'))
            : [];
        update_post_meta($post_id, 'lpo_sources', $sources);
        return (int) $post_id;
    }

    /**
     * Render data for the knowledge panel. Returns nothing unless a caller
     * has opted in; the default path must never carry note bodies.
     */
    public static function get_visible_notes(): array {
        $posts = get_posts([
            'post_type' => 'astral_note',
            'post_status' => 'private',
            'numberposts' => -1,
            'orderby' => 'title',
            'order' => 'ASC',
        ]);
        $notes = [];
        foreach ($posts as $post) {
            $notes[] = [
                'title' => $post->post_title,
                'excerpt' => $post->post_excerpt,
                'content' => $post->post_content,
                'sources' => (array) get_post_meta($post->ID, 'lpo_sources', true),
            ];
        }
        return $notes;
    }
}
