# Tests for nginx-certbot-safe-reload
from pathlib import Path
import stat
import subprocess


def _is_executable(path: Path) -> bool:
    st = path.stat()
    return bool(st.st_mode & stat.S_IXUSR)


def test_nginx_config_is_valid():
    """nginx -t should succeed with the final configuration."""
    result = subprocess.run(
        ["nginx", "-t"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    assert result.returncode == 0, f"nginx -t failed: {result.stderr}"


def test_nginx_safe_reload_script():
    """nginx_safe_reload.sh should exist, be executable, and gate reloads behind nginx -t."""
    path = Path("/usr/local/bin/nginx_safe_reload.sh")
    assert path.exists(), "nginx_safe_reload.sh is missing"
    assert _is_executable(path), "nginx_safe_reload.sh must be executable"

    content = path.read_text(encoding="utf-8")
    assert "set -euo pipefail" in content, "nginx_safe_reload.sh must use 'set -euo pipefail'"
    assert "nginx -t" in content, "nginx_safe_reload.sh must run 'nginx -t'"
    assert "nginx -s reload" in content, "nginx_safe_reload.sh must reload via 'nginx -s reload'"


def test_deploy_vhost_uses_atomic_mv():
    """deploy_vhost.sh should write via a temp file and atomically mv into place."""
    path = Path("/usr/local/bin/deploy_vhost.sh")
    assert path.exists(), "deploy_vhost.sh is missing"
    assert _is_executable(path), "deploy_vhost.sh must be executable"

    content = path.read_text(encoding="utf-8")
    assert ".tmp" in content, "deploy_vhost.sh should use a temporary .tmp file"
    assert "mv " in content, "deploy_vhost.sh should mv the temp file into place"


def test_certbot_hook_calls_safe_reload():
    """Certbot deploy hook must call nginx_safe_reload.sh instead of nginx directly."""
    path = Path("/etc/letsencrypt/renewal-hooks/deploy/nginx-reload.sh")
    assert path.exists(), "nginx-reload.sh hook is missing"
    assert _is_executable(path), "nginx-reload.sh must be executable"

    content = path.read_text(encoding="utf-8")
    assert "/usr/local/bin/nginx_safe_reload.sh" in content, (
        "Certbot hook must call nginx_safe_reload.sh"
    )
    # We don't want the hook to call nginx directly anymore
    assert "nginx -s" not in content, "Certbot hook should not call 'nginx -s' directly"


def test_postmortem_exists_and_has_required_sections():
    """postmortem.md should exist and contain required headings."""
    path = Path("/app/postmortem.md")
    assert path.exists(), "postmortem.md is missing"

    text = path.read_text(encoding="utf-8")
    for heading in [
        "Root cause",
        "Impact",
        "Timeline",
        "Detection",
        "Preventive measures",
    ]:
        assert heading in text, f"postmortem.md missing heading: {heading}"
