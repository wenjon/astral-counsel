<?php

defined('ABSPATH') || exit;

/**
 * Data access for anonymous astral sessions.
 *
 * Only hashed tokens and hashed IPs are stored. The clear-text public token
 * is returned once to the client on create and is never persisted, so a
 * database read cannot hand out a live session handle.
 */
final class LPO_Session_Repository {

    private const TURN_LIMIT = 12;
    private const SESSION_TTL_HOURS = 24;

    private wpdb $wpdb;
    private string $sessions_table;
    private string $identities_table;

    public function __construct(wpdb $wpdb) {
        $this->wpdb = $wpdb;
        $this->sessions_table = $wpdb->prefix . 'astral_sessions';
        $this->identities_table = $wpdb->prefix . 'astral_identities';
    }

    /** Create both tables with dbDelta (idempotent). */
    public function create_schema(): void {
        global $wp_charset_collate;
        require_once ABSPATH . 'wp-admin/includes/upgrade.php';

        $charset = $wp_charset_collate ?: '';

        $sessions_sql = "CREATE TABLE {$this->sessions_table} (
            id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
            public_token_hash CHAR(64) NOT NULL,
            mode VARCHAR(16) NOT NULL,
            locale VARCHAR(12) NOT NULL,
            user_id BIGINT UNSIGNED NULL,
            chart_json LONGTEXT NOT NULL,
            history_json LONGTEXT NOT NULL,
            phase VARCHAR(16) NOT NULL DEFAULT 'consulting',
            turn_count SMALLINT UNSIGNED NOT NULL DEFAULT 0,
            ip_hash CHAR(64) NOT NULL,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL,
            expires_at DATETIME NOT NULL,
            PRIMARY KEY  (id),
            UNIQUE KEY public_token_hash (public_token_hash),
            KEY ip_hash (ip_hash),
            KEY expires_at (expires_at)
        ) {$charset};";

        $identities_sql = "CREATE TABLE {$this->identities_table} (
            id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
            provider VARCHAR(24) NOT NULL,
            provider_subject_hash CHAR(64) NOT NULL,
            user_id BIGINT UNSIGNED NOT NULL,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL,
            PRIMARY KEY  (id),
            UNIQUE KEY provider_subject (provider, provider_subject_hash),
            KEY user_id (user_id)
        ) {$charset};";

        dbDelta($sessions_sql);
        dbDelta($identities_sql);
    }

    /** Drop both tables — used on uninstall. */
    public function drop_schema(): void {
        $this->wpdb->query("DROP TABLE IF EXISTS {$this->sessions_table}");
        $this->wpdb->query("DROP TABLE IF EXISTS {$this->identities_table}");
    }

    /**
     * Create a session.
     *
     * @return array{token: string, id: int} The clear-text token (once) and row id.
     */
    public function create(array $data): array {
        $token = bin2hex(random_bytes(32));
        $now = $this->utc_now();
        $expires = gmdate('Y-m-d H:i:s', time() + self::SESSION_TTL_HOURS * 3600);

        $this->wpdb->insert(
            $this->sessions_table,
            [
                'public_token_hash' => $this->hash_token($token),
                'mode' => (string) ($data['mode'] ?? 'quick'),
                'locale' => (string) ($data['locale'] ?? 'en'),
                'user_id' => isset($data['user_id']) ? (int) $data['user_id'] : null,
                'chart_json' => wp_json_encode($data['chart'] ?? []),
                'history_json' => wp_json_encode($data['history'] ?? []),
                'phase' => (string) ($data['phase'] ?? 'consulting'),
                'turn_count' => 0,
                'ip_hash' => $this->hash_ip((string) ($data['ip'] ?? '')),
                'created_at' => $now,
                'updated_at' => $now,
                'expires_at' => $expires,
            ],
            ['%s', '%s', '%s', '%d', '%s', '%s', '%s', '%d', '%s', '%s', '%s', '%s']
        );

        if ($this->wpdb->last_error !== '') {
            return [];
        }

        return ['token' => $token, 'id' => (int) $this->wpdb->insert_id];
    }

    /** Find a live (unexpired) session by its clear-text token. */
    public function find_by_token(string $token) {
        return $this->wpdb->get_row(
            $this->wpdb->prepare(
                "SELECT * FROM {$this->sessions_table}
                 WHERE public_token_hash = %s AND expires_at > UTC_TIMESTAMP()
                 LIMIT 1",
                $this->hash_token($token)
            )
        );
    }

    /** Count sessions created by an IP within the last $window seconds. */
    public function count_recent(string $ip, int $window): int {
        $since = gmdate('Y-m-d H:i:s', time() - max(0, $window));
        $count = $this->wpdb->get_var(
            $this->wpdb->prepare(
                "SELECT COUNT(*) FROM {$this->sessions_table}
                 WHERE ip_hash = %s AND created_at >= %s",
                $this->hash_ip($ip),
                $since
            )
        );
        return (int) $count;
    }

    /**
     * Append a message pair to a session and advance the turn counter inside
     * a transaction, so two simultaneous requests cannot both win the last
     * slot. Returns WP_Error('turn_limit') once the cap is reached.
     */
    public function append_message($session, string $user_message, string $assistant_message) {
        $id = (int) ($session->id ?? 0);
        if ($id <= 0) {
            return new WP_Error('invalid_session', 'Session id is missing.');
        }

        $this->wpdb->query('START TRANSACTION');
        try {
            $row = $this->wpdb->get_row(
                $this->wpdb->prepare(
                    "SELECT turn_count, history_json FROM {$this->sessions_table}
                     WHERE id = %d AND expires_at > UTC_TIMESTAMP() FOR UPDATE",
                    $id
                )
            );
            if ($row === null) {
                $this->wpdb->query('ROLLBACK');
                return new WP_Error('session_expired', 'Session not found or expired.');
            }

            $turns = (int) $row->turn_count;
            if ($turns >= self::TURN_LIMIT) {
                $this->wpdb->query('ROLLBACK');
                return new WP_Error('turn_limit', 'Session turn limit reached.');
            }

            $history = json_decode((string) $row->history_json, true);
            if (!is_array($history)) {
                $history = [];
            }
            $history[] = ['role' => 'user', 'content' => $user_message];
            $history[] = ['role' => 'assistant', 'content' => $assistant_message];

            $this->wpdb->update(
                $this->sessions_table,
                [
                    'history_json' => wp_json_encode($history),
                    'turn_count' => $turns + 1,
                    'updated_at' => $this->utc_now(),
                ],
                ['id' => $id],
                ['%s', '%d', '%s'],
                ['%d']
            );

            if ($this->wpdb->last_error !== '') {
                $this->wpdb->query('ROLLBACK');
                return new WP_Error('db_error', 'Could not update the session.');
            }
            $this->wpdb->query('COMMIT');
            return $turns + 1;
        } catch (Throwable $e) {
            $this->wpdb->query('ROLLBACK');
            return new WP_Error('db_error', 'Could not update the session.');
        }
    }

    /**
     * Link an anonymous session to a user after they sign in with Google.
     * Returns false for an unknown/expired token so a stale browser cannot
     * attach its old session to a different account.
     */
    public function associate_user(string $token, int $user_id): bool {
        $session = $this->find_by_token($token);
        if ($session === null || $user_id <= 0) {
            return false;
        }
        $this->wpdb->update(
            $this->sessions_table,
            ['user_id' => $user_id, 'updated_at' => $this->utc_now()],
            ['id' => (int) $session->id],
            ['%d', '%s'],
            ['%d']
        );
        return $this->wpdb->last_error === '';
    }

    /** Delete every expired session; returns the number of rows removed. */
    public function purge_expired(): int {
        $deleted = $this->wpdb->query(
            "DELETE FROM {$this->sessions_table} WHERE expires_at <= UTC_TIMESTAMP()"
        );
        return $deleted === false ? 0 : (int) $deleted;
    }

    /** Update the final report and phase for a session. */
    public function save_report($session, string $report_json, string $phase = 'complete'): bool {
        $id = (int) ($session->id ?? 0);
        if ($id <= 0) {
            return false;
        }
        $this->wpdb->update(
            $this->sessions_table,
            [
                'chart_json' => $report_json,
                'phase' => $phase,
                'updated_at' => $this->utc_now(),
            ],
            ['id' => $id],
            ['%s', '%s', '%s'],
            ['%d']
        );
        return $this->wpdb->last_error === '';
    }

    private function hash_token(string $token): string {
        return hash('sha256', $token);
    }

    private function hash_ip(string $ip): string {
        // Salt with a site secret so the hash cannot be reversed by trying IPs.
        return hash('sha256', $ip . '|' . wp_salt('auth'));
    }

    private function utc_now(): string {
        return gmdate('Y-m-d H:i:s');
    }
}
