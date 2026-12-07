<?php
/**
 * Minimal WordPress shim so the plugin contract tests can run offline on a
 * workstation without WordPress or a database.
 *
 * Canonical results still come from `wp eval-file` on the real site; this only
 * removes the network round trip while developing. Test-only, never shipped.
 *
 * Run one test:  php -d extension_dir=<php>\ext -d extension=php_openssl.dll \
 *                    tests/plugin/local/run-test.php test-google-auth.php
 */

define('ABSPATH', __DIR__ . '/wp-stub/');
define('WP_PLUGIN_DIR', dirname(__DIR__, 3) . '/plugin');

$GLOBALS['lpo_shim_transients'] = [];
$GLOBALS['lpo_shim_users'] = [];
$GLOBALS['lpo_shim_meta'] = [];
$GLOBALS['lpo_shim_next_user'] = 100;
$GLOBALS['lpo_shim_filters'] = [];
$GLOBALS['lpo_shim_last_cookie'] = 0;
$GLOBALS['lpo_shim_current_user'] = 0;

function set_transient($key, $value, $ttl = 0)
{
    $GLOBALS['lpo_shim_transients'][$key] = [
        'value' => $value,
        'expires' => $ttl > 0 ? time() + (int) $ttl : 0,
    ];
    return true;
}

function get_transient($key)
{
    $entry = $GLOBALS['lpo_shim_transients'][$key] ?? null;
    if ($entry === null) {
        return false;
    }
    if ($entry['expires'] > 0 && $entry['expires'] <= time()) {
        unset($GLOBALS['lpo_shim_transients'][$key]);
        return false;
    }
    return $entry['value'];
}

function delete_transient($key)
{
    unset($GLOBALS['lpo_shim_transients'][$key]);
    return true;
}

function wp_json_encode($data, $flags = 0, $depth = 512)
{
    return json_encode($data, $flags, $depth);
}

function wp_salt($scheme = 'auth')
{
    return 'lpo-shim-salt-' . $scheme;
}

class WP_Error
{
    private $code;
    private $message;

    public function __construct($code = '', $message = '')
    {
        $this->code = $code;
        $this->message = $message;
    }

    public function get_error_code()
    {
        return $this->code;
    }

    public function get_error_message()
    {
        return $this->message;
    }
}

function is_wp_error($thing)
{
    return $thing instanceof WP_Error;
}

function rest_ensure_response($data)
{
    return $data;
}

function is_email($email)
{
    return filter_var((string) $email, FILTER_VALIDATE_EMAIL);
}

function sanitize_text_field($text)
{
    return trim(strip_tags((string) $text));
}

function wp_generate_password($length = 12, $special = false, $extra = false)
{
    return str_repeat('p', max(1, (int) $length));
}

function add_filter($hook, $callback, $priority = 10, $args = 1)
{
    $GLOBALS['lpo_shim_filters'][$hook][] = $callback;
    return true;
}

function has_filter($hook, $callback = false)
{
    return isset($GLOBALS['lpo_shim_filters'][$hook]);
}

function home_url($path = '/')
{
    return 'https://luckplusone.cfifa.com' . $path;
}

function esc_url_raw($url)
{
    return (string) $url;
}

function add_query_arg($args, $url = '')
{
    $separator = str_contains((string) $url, '?') ? '&' : '?';
    return $url . $separator . http_build_query($args);
}

function wp_parse_url($url, $component = -1)
{
    return $component === -1 ? parse_url($url) : parse_url($url, $component);
}

function wp_create_nonce($action = -1)
{
    return 'shim-nonce';
}

function wp_verify_nonce($nonce, $action = -1)
{
    return is_string($nonce) && $nonce === 'shim-nonce' ? 1 : false;
}

function is_user_logged_in()
{
    return (int) ($GLOBALS['lpo_shim_current_user'] ?? 0) > 0;
}

function get_current_user_id()
{
    return (int) ($GLOBALS['lpo_shim_current_user'] ?? 0);
}

function wp_logout()
{
    $GLOBALS['lpo_shim_last_cookie'] = 0;
    wp_set_current_user(0);
}

function wp_set_current_user($user_id)
{
    $GLOBALS['lpo_shim_current_user'] = (int) $user_id;
}

function get_users($args = [])
{
    $meta_key = (string) ($args['meta_key'] ?? '');
    $meta_value = (string) ($args['meta_value'] ?? '');
    $found = [];
    foreach (array_keys($GLOBALS['lpo_shim_users']) as $user_id) {
        if ($meta_key !== ''
            && ($GLOBALS['lpo_shim_meta'][$user_id][$meta_key] ?? null) === $meta_value) {
            $found[] = $user_id;
        }
    }
    return $found;
}

function wp_insert_user($data)
{
    $user_id = (int) $GLOBALS['lpo_shim_next_user']++;
    $GLOBALS['lpo_shim_users'][$user_id] = [
        'ID' => $user_id,
        'user_login' => (string) ($data['user_login'] ?? ''),
        'user_email' => (string) ($data['user_email'] ?? ''),
        'user_pass' => (string) ($data['user_pass'] ?? ''),
        'display_name' => (string) ($data['display_name'] ?? ''),
        'roles' => [(string) ($data['role'] ?? 'customer')],
    ];
    $GLOBALS['lpo_shim_meta'][$user_id] = [];
    if (isset($data['first_name'])) {
        $GLOBALS['lpo_shim_meta'][$user_id]['first_name'] = $data['first_name'];
    }
    if (isset($data['last_name'])) {
        $GLOBALS['lpo_shim_meta'][$user_id]['last_name'] = $data['last_name'];
    }
    return $user_id;
}

function wp_delete_user($user_id)
{
    unset($GLOBALS['lpo_shim_users'][$user_id], $GLOBALS['lpo_shim_meta'][$user_id]);
    return true;
}

function get_user_meta($user_id, $key = '', $single = false)
{
    $value = $GLOBALS['lpo_shim_meta'][$user_id][$key] ?? '';
    return $single ? $value : ($value === '' ? [] : [$value]);
}

function update_user_meta($user_id, $key, $value)
{
    $GLOBALS['lpo_shim_meta'][$user_id][$key] = $value;
    return true;
}

function get_userdata($user_id)
{
    $row = $GLOBALS['lpo_shim_users'][$user_id] ?? null;
    return $row === null ? false : (object) $row;
}

function wp_set_auth_cookie($user_id, $remember = false)
{
    $GLOBALS['lpo_shim_last_cookie'] = (int) $user_id;
}

function get_avatar_url($user_id)
{
    return 'https://example.test/avatar';
}

function wc_get_account_endpoint_url($endpoint)
{
    return 'https://luckplusone.cfifa.com/my-account/';
}

function wp_remote_get($url, $args = [])
{
    return ['response' => ['code' => 404], 'body' => '', 'headers' => []];
}
