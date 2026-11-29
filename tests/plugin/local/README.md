# Offline PHP test harness

`tests/plugin/*.php` are written for `wp eval-file` on the real site: they load
the plugin classes out of `WP_PLUGIN_DIR` and use real WordPress functions.

`run-test.php` + `wp-shim.php` let the same files run on a workstation with
nothing but the PHP CLI: the shim defines `ABSPATH`, `WP_PLUGIN_DIR` and an
in-memory implementation of the handful of WordPress functions the tests touch
(transients, users, meta, `wp_json_encode`, `home_url`). No database, no
network, no WordPress install.

```powershell
$phpDir = Split-Path (Get-Command php).Source
$env:OPENSSL_CONF = "$phpDir\extras\ssl\openssl.cnf"   # Windows only: key generation
php -d "extension_dir=$phpDir\ext" -d extension=php_openssl.dll `
  tests\plugin\local\run-test.php test-google-auth.php
```

Rules of the road:

- The shim exists only to shorten the loop while developing. Results from
  `wp eval-file` on the real site are the ones that count.
- Sections that need `rest_get_server()` skip themselves when it is missing
  (`test-auth-controller.php`'s `/me` block), so the same file still runs in
  both places.
- Do not reach top-level variables through `global` in a test file: this
  harness `require`s the file at global scope, but `wp eval-file` evaluates it
  inside a method, where those variables are locals. (This bit the RS256 test
  once: it passed here and failed on the host.) Shared fixtures belong in a
  function static instead.
- Never add plugin logic here. If a test needs a WordPress function the shim
  lacks, add the smallest faithful stand-in, not a pretend-success stub.
