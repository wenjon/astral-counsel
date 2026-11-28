<?php

defined('ABSPATH') || exit;

require_once __DIR__ . '/class-knowledge-notes.php';

/**
 * Knowledge panel state and render data.
 *
 * The server never includes article bodies or source URLs in any response
 * unless the caller has explicitly enabled knowledge mode. The browser keeps
 * the opt-in in sessionStorage under a fixed key, so it survives reloads and
 * language switches but dies with the tab session.
 */
final class LPO_Knowledge_Panel {

    private const STORAGE_KEY = 'lpoAstralSources';

    /**
     * Resolve knowledge mode from a URL parameter and the stored session flag.
     *
     * "1" turns mode on; "0" turns it off and clears any stored flag; any
     * other value is ignored and the stored flag is left as-is.
     */
    public static function resolve_state(?string $parameter, bool $stored): bool {
        if ($parameter === '1') {
            return true;
        }
        if ($parameter === '0') {
            return false;
        }
        return $stored;
    }

    public static function storage_key(): string {
        return self::STORAGE_KEY;
    }

    /**
     * Data for the panel. In hidden mode this is an empty shell with no text
     * or URLs at all, so it can be embedded in any page without leaking.
     */
    public static function render_data(bool $enabled): array {
        if (!$enabled) {
            return ['enabled' => false, 'notes' => []];
        }
        return [
            'enabled' => true,
            'notes' => LPO_Knowledge_Notes::get_visible_notes(),
        ];
    }

    /** Render the panel markup only when enabled; otherwise output nothing. */
    public static function render_panel(bool $enabled): void {
        if (!$enabled) {
            return;
        }
        $data = self::render_data(true);
        echo '<section data-testid="knowledge-notes" class="lpo-knowledge-notes">';
        foreach ($data['notes'] as $note) {
            echo '<article class="lpo-note">';
            echo '<h3>' . esc_html($note['title']) . '</h3>';
            echo '<p>' . esc_html($note['excerpt']) . '</p>';
            echo wp_kses_post($note['content']);
            if (!empty($note['sources'])) {
                echo '<ul class="lpo-note-sources">';
                foreach ($note['sources'] as $url) {
                    echo '<li><a href="' . esc_url($url) . '" rel="nofollow noopener">' . esc_html($url) . '</a></li>';
                }
                echo '</ul>';
            }
            echo '</article>';
        }
        echo '</section>';
    }
}
