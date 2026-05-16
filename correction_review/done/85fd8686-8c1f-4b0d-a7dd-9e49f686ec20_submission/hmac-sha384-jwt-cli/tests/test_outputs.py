import os
import subprocess
import jwt
import json
import sqlite3
import time

def test_system_initialization():
    """Test that the system initializes correctly with config and database."""
    assert os.path.exists("/app/jwt_config.json"), "Config file not created"
    assert os.path.exists("/app/jwt.db"), "Database not created"
    assert os.path.exists("/app/jwt.log"), "Log file not created"

    with open("/app/jwt_config.json", "r") as f:
        config = json.load(f)
        assert config["database_schema_version"] == 1
        assert config["key_rotation_enabled"] is True

def test_cli_exists():
    assert os.path.exists("/app/jwt_cli.py"), "jwt_cli.py not found"

def test_generate_command():
    # First initialize the system
    init_result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "init"],
        capture_output=True,
        text=True
    )
    assert init_result.returncode == 0, f"Init failed: {init_result.stderr}"

    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "generate", "testuser", "60"],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0, f"Generate failed: {result.stderr}"
    assert result.stdout.strip(), "No token generated"
    token = result.stdout.strip()
    assert len(token) > 0, "Token is empty"

def test_token_structure():
    # Initialize system first
    init_result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "init"],
        capture_output=True,
        text=True
    )
    assert init_result.returncode == 0

    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "generate", "alice", "30"],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0
    token = result.stdout.strip()

    secret_key_path = "/app/secret.key"
    assert os.path.exists(secret_key_path), "Secret key file not created"

    with open(secret_key_path, "r") as f:
        secret_key = f.read().strip()

    try:
        payload = jwt.decode(token, secret_key, algorithms=["HS384"])
        assert "username" in payload, "Token missing username claim"
        assert "exp" in payload, "Token missing exp claim"
        assert "jti" in payload, "Token missing jti claim"
        assert payload["username"] == "alice", "Username mismatch"
    except jwt.InvalidTokenError as e:
        assert False, f"Invalid token: {e}"

def test_token_uses_hs384_algorithm():
    # Initialize system first
    init_result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "init"],
        capture_output=True,
        text=True
    )
    assert init_result.returncode == 0

    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "generate", "testuser", "60"],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0
    token = result.stdout.strip()

    header = jwt.get_unverified_header(token)
    assert header["alg"] == "HS384", f"Token algorithm should be HS384, got {header.get('alg')}"

def test_verify_valid_token():
    # Initialize system first
    init_result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "init"],
        capture_output=True,
        text=True
    )
    assert init_result.returncode == 0

    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "generate", "testuser", "60"],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0
    token = result.stdout.strip()

    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "verify", token],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0, f"Verify failed: {result.stderr}"
    assert "Valid" in result.stdout, "Verification should pass"

def test_verify_invalid_token():
    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "verify", "invalid.token.here"],
        capture_output=True,
        text=True
    )
    
    assert result.returncode != 0, "Verify should fail for invalid token"
    assert "Invalid" in result.stdout, "Should report invalid token"

def test_verify_expired_token():
    # Initialize system first
    init_result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "init"],
        capture_output=True,
        text=True
    )
    assert init_result.returncode == 0

    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "generate", "testuser", "0"],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0
    token = result.stdout.strip()

    time.sleep(2)

    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "verify", token],
        capture_output=True,
        text=True
    )

    assert result.returncode != 0, "Verify should fail for expired token"
    assert "expired" in result.stdout.lower(), "Should report expired token"

def test_refresh_token():
    # Initialize system first
    init_result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "init"],
        capture_output=True,
        text=True
    )
    assert init_result.returncode == 0

    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "generate", "testuser", "60"],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0
    original_token = result.stdout.strip()

    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "refresh", original_token],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0, f"Refresh failed: {result.stderr}"
    new_token = result.stdout.strip()
    assert new_token != original_token, "New token should be different"
    assert len(new_token) > 0, "New token should not be empty"

def test_refresh_preserves_username():
    # Initialize system first
    init_result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "init"],
        capture_output=True,
        text=True
    )
    assert init_result.returncode == 0

    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "generate", "alice", "60"],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0
    original_token = result.stdout.strip()

    with open("/app/secret.key", "r") as f:
        secret_key = f.read().strip()

    original_payload = jwt.decode(original_token, secret_key, algorithms=["HS384"])

    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "refresh", original_token],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0
    new_token = result.stdout.strip()

    new_payload = jwt.decode(new_token, secret_key, algorithms=["HS384"])
    assert new_payload["username"] == original_payload["username"], "Username should be preserved"

def test_revoke_token():
    # Initialize system first
    init_result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "init"],
        capture_output=True,
        text=True
    )
    assert init_result.returncode == 0

    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "generate", "testuser", "60"],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0
    token = result.stdout.strip()

    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "revoke", token],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0, f"Revoke failed: {result.stderr}"
    assert "revoked successfully" in result.stdout.lower(), "Should report success"

def test_revoked_token_cannot_verify():
    # Initialize system first
    init_result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "init"],
        capture_output=True,
        text=True
    )
    assert init_result.returncode == 0

    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "generate", "testuser", "60"],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0
    token = result.stdout.strip()

    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "revoke", token],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0

    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "verify", token],
        capture_output=True,
        text=True
    )

    assert result.returncode != 0, "Verify should fail for revoked token"
    assert "revoked" in result.stdout.lower(), "Should report revoked token"

def test_revoked_token_cannot_refresh():
    # Initialize system first
    init_result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "init"],
        capture_output=True,
        text=True
    )
    assert init_result.returncode == 0

    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "generate", "testuser", "60"],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0
    token = result.stdout.strip()

    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "revoke", token],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0

    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "refresh", token],
        capture_output=True,
        text=True
    )

    assert result.returncode != 0, "Refresh should fail for revoked token"

def test_secret_key_file_exists():
    # Initialize system first
    init_result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "init"],
        capture_output=True,
        text=True
    )
    assert init_result.returncode == 0

    assert os.path.exists("/app/secret.key"), "Secret key file should exist"

def test_secret_key_permissions():
    # Initialize system first
    init_result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "init"],
        capture_output=True,
        text=True
    )
    assert init_result.returncode == 0

    file_stat = os.stat("/app/secret.key")
    mode = file_stat.st_mode & 0o777
    assert mode == 0o600, f"Secret key should have 600 permissions, got {oct(mode)}"

def test_database_schema():
    """Test that database has correct initial schema."""
    conn = sqlite3.connect("/app/jwt.db")
    cursor = conn.cursor()

    # Check schema version
    cursor.execute("SELECT version FROM schema_version")
    version = cursor.fetchone()[0]
    assert version == 1

    # Check tables exist
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]
    assert "tokens" in tables
    assert "revoked_tokens" in tables
    assert "schema_version" in tables

    conn.close()

def test_key_rotation():
    """Test key rotation functionality."""
    # Get initial key
    with open("/app/secret.key", "r") as f:
        initial_key = f.read().strip()

    # Rotate keys
    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "rotate-keys"],
        capture_output=True,
        text=True
    )
    assert result.returncode == 0
    assert "Keys rotated successfully" in result.stdout

    # Check new key is different
    with open("/app/secret.key", "r") as f:
        new_key = f.read().strip()
    assert new_key != initial_key

    # Check old keys are stored
    assert os.path.exists("/app/old_keys.json")
    with open("/app/old_keys.json", "r") as f:
        old_keys = json.load(f)
        assert len(old_keys) > 0
        assert old_keys[0]["key"] == initial_key

def test_database_migration():
    """Test database schema migration."""
    # Migrate database
    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "migrate-db"],
        capture_output=True,
        text=True
    )
    assert result.returncode == 0
    assert "Database migrated to version 2" in result.stdout

    # Verify schema version updated
    conn = sqlite3.connect("/app/jwt.db")
    cursor = conn.cursor()
    cursor.execute("SELECT version FROM schema_version ORDER BY version DESC LIMIT 1")
    version = cursor.fetchone()[0]
    assert version == 2

    # Check new columns exist
    cursor.execute("PRAGMA table_info(tokens)")
    columns = [row[1] for row in cursor.fetchall()]
    assert "metadata" in columns
    assert "last_rotated" in columns

    conn.close()

def test_backward_compatibility_after_rotation():
    """Test that tokens still work with old keys after rotation."""
    # Generate token before rotation
    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "generate", "compatibility_test", "120"],
        capture_output=True,
        text=True
    )
    assert result.returncode == 0
    old_token = result.stdout.strip()

    # Rotate keys
    subprocess.run(["python3", "/app/jwt_cli.py", "rotate-keys"], capture_output=True)

    # Old token should still verify (backward compatibility)
    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "verify", old_token],
        capture_output=True,
        text=True
    )
    assert result.returncode == 0
    assert "Valid" in result.stdout

def test_configuration_management():
    """Test configuration updates."""
    # Update log level
    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "update-config", "log_level", "DEBUG"],
        capture_output=True,
        text=True
    )
    assert result.returncode == 0
    assert "Configuration updated" in result.stdout

    # Verify config file updated
    with open("/app/jwt_config.json", "r") as f:
        config = json.load(f)
        assert config["log_level"] == "DEBUG"

def test_system_status():
    """Test status reporting."""
    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "status"],
        capture_output=True,
        text=True
    )
    assert result.returncode == 0

    status = json.loads(result.stdout)
    assert "active_tokens" in status
    assert "revoked_tokens" in status
    assert "schema_version" in status
    assert "config" in status
    assert status["schema_version"] == 2  # After migration

def test_error_recovery():
    """Test recovery functionality."""
    result = subprocess.run(
        ["python3", "/app/jwt_cli.py", "recover"],
        capture_output=True,
        text=True
    )
    assert result.returncode == 0
    assert "Recovery completed" in result.stdout

def test_concurrent_operations():
    """Test that database handles concurrent operations."""
    tokens = []
    for i in range(3):
        result = subprocess.run(
            ["python3", "/app/jwt_cli.py", "generate", f"concurrent_user_{i}", "60"],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0
        tokens.append(result.stdout.strip())

    # Verify all tokens
    for token in tokens:
        result = subprocess.run(
            ["python3", "/app/jwt_cli.py", "verify", token],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0

def test_log_file_creation():
    """Test that operations are logged."""
    assert os.path.exists("/app/jwt.log"), "Log file should exist"

    # Check log has content
    with open("/app/jwt.log", "r") as f:
        log_content = f.read()
        assert len(log_content) > 0, "Log file should have content"

