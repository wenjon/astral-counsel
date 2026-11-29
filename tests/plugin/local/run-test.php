<?php
/**
 * Run one plugin contract test against the offline WordPress shim.
 *
 * Usage: php tests/plugin/local/run-test.php test-google-auth.php
 * Windows note: WinGet's PHP ships openssl but does not load it by default:
 *   php -d extension_dir=<php>\ext -d extension=php_openssl.dll \
 *       tests/plugin/local/run-test.php test-google-auth.php
 */

require __DIR__ . '/wp-shim.php';

$name = $argv[1] ?? '';
if ($name === '' || str_contains($name, '..')) {
    fwrite(STDERR, "usage: php tests/plugin/local/run-test.php <test-file-name.php>\n");
    exit(2);
}

$path = dirname(__DIR__) . '/' . $name;
if (!file_exists($path)) {
    fwrite(STDERR, "missing test file: {$path}\n");
    exit(2);
}

require $path;
