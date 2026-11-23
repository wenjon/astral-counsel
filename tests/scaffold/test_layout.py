from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_required_project_files_exist():
    required = [
        "plugin/luckplusone-astral-oracle/luckplusone-astral-oracle.php",
        "plugin/luckplusone-astral-oracle/includes/class-plugin.php",
        "services/astral-oracle/pyproject.toml",
        "deploy/scripts/backup-luckplusone.sh",
        "tests/e2e/package.json",
        ".gitignore",
    ]
    for relative in required:
        assert (PROJECT_ROOT / relative).is_file(), relative


def test_backup_script_declares_all_targets():
    script = (PROJECT_ROOT / "deploy/scripts/backup-luckplusone.sh").read_text(
        encoding="utf-8"
    )
    for token in [
        "wp-content",
        "/usr/local/bin/wp db export",
        "nginx.conf",
        "woocommerce_enable_guest_checkout",
        "comment_registration",
    ]:
        assert token in script
