<?php

defined('ABSPATH') || exit;

final class LPO_Astral_Plugin {
    private static ?self $instance = null;

    public static function instance(): self {
        return self::$instance ??= new self();
    }

    public static function activate(): void {}
    public static function deactivate(): void {}
    public function boot(): void {}
}
