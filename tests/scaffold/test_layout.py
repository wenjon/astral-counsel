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


def test_backup_script_dry_run_lists_all_targets():
    import subprocess

    script = PROJECT_ROOT / "deploy/scripts/backup-luckplusone.sh"
    result = subprocess.run(
        ["bash", str(script), "--dry-run"],
        check=True,
        capture_output=True,
        text=True,
    )
    output = result.stdout
    for token in [
        "wp-content.tar.gz",
        "database.sql",
        "nginx.conf",
        "guest-checkout.txt",
        "comment-registration.txt",
    ]:
        assert token in output
