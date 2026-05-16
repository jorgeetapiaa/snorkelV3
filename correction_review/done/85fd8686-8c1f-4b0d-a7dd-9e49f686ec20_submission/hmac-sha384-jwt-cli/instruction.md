# Implement Advanced JWT Key Rotation System

Build a sophisticated JWT token management system with automated key rotation, configuration management, and database schema evolution. The system must handle secure key transitions while maintaining token validity and include logging and recovery mechanisms.

## Requirements

1. **Initial Setup and Configuration**:
   - Create a configuration file at `/app/jwt_config.json` with these exact keys: `version`, `database_schema_version`, `key_rotation_enabled`, `key_rotation_interval_hours`, `max_old_keys`, `log_level`, `backup_enabled`
   - Initialize the system with `jwt-cli init` command and return exit code 0
   - Generate initial secret key and store it securely at `/app/secret.key`
   - Create database schema for token management at `/app/jwt.db`

2. **Key Rotation System**:
   - Implement `jwt-cli rotate-keys` to generate new secret keys and return exit code 0
   - Store old keys in `/app/old_keys.json` file for backward compatibility
   - Maintain backward compatibility with old keys for 24 hours during transition
   - Update all active tokens to use new keys
   - Log key rotation events to `/app/jwt.log`

3. **Enhanced Token Operations**:
   - `jwt-cli generate <username> <expires_in_minutes>`: Create tokens with these exact JWT claims: `username`, `exp`, `jti`, `iat`
   - `jwt-cli verify <token>`: Verify tokens and output exactly "Valid" or "Invalid: <reason>". Return exit code 0 for valid tokens, non-zero for invalid tokens.
   - `jwt-cli refresh <token>`: Refresh tokens with updated metadata. Return exit code 0 on success, non-zero on failure.
   - `jwt-cli revoke <token>`: Revoke tokens and output "Token revoked successfully"

4. **Database Schema Management**:
   - Start with basic schema (version 1) for token storage in `/app/jwt.db`
   - The initial `schema_version` table must contain version 1
   - Create `schema_version` table to track database version
   - Implement schema migration to version 2 with additional `metadata` and `last_rotated` columns in `tokens` table
   - Use `jwt-cli migrate-db` to upgrade database schema from v1 to v2 and return exit code 0 on success
   - Handle migration errors gracefully

5. **Configuration and Recovery**:
   - Support `jwt-cli update-config <key> <value>` for runtime configuration updates and return exit code 0 on success
   - Implement `jwt-cli status` to show system health as JSON output with keys: `active_tokens`, `revoked_tokens`, `schema_version`, `current_key_age_hours`, `old_keys_count`, `config` and return exit code 0
   - Add `jwt-cli recover` to restore system state, output "Recovery completed - checked system integrity", and return exit code 0
   - Log all operations to `/app/jwt.log` with structured format

6. **Error Handling and Edge Cases**:
   - Handle expired keys during rotation gracefully
   - Recover from database corruption using log-based recovery
   - Manage concurrent access to shared resources
   - Validate configuration changes before applying them

## Files

- Input: Create `/app/jwt_cli.py` as the main CLI tool
- Output: The CLI tool must be executable and functional
- Storage: Secret key in `/app/secret.key`, main database in `/app/jwt.db`, config in `/app/jwt_config.json`, logs in `/app/jwt.log`

## Initial Configuration Structure

The `/app/jwt_config.json` file must be initialized with these exact values:
```json
{
  "version": "1.0",
  "database_schema_version": 1,
  "key_rotation_enabled": true,
  "key_rotation_interval_hours": 24,
  "max_old_keys": 3,
  "log_level": "INFO",
  "backup_enabled": true
}
```

## Constraints

- Use PyJWT==2.8.0 for JWT operations
- Use sqlite3 (built-in Python module) for database storage
- All tokens must use HS384 algorithm (HMAC-SHA384, not HS256 or HS512)
- Secret key must be at least 48 bytes long and stored as UTF-8 encoded text
- Token `jti` must be a UUID or similar unique identifier
- JWT tokens must include these exact claims: `username`, `exp`, `jti`, `iat`
- The CLI must use argparse or similar for command-line argument parsing
- All operations must handle errors gracefully with clear error messages
- Database file must be located at `/app/jwt.db`
- Old keys must be stored in `/app/old_keys.json`
- Secret key file must have permissions 0o600
- Configuration file must be valid JSON format

## Example Usage

```bash
# Initialize the system
python /app/jwt_cli.py init

# Generate a token (expires in 60 minutes)
python /app/jwt_cli.py generate alice 60
# Output: eyJhbGciOiJIUzM4NCIsInR5cCI6IkpXVCJ9...

# Verify a valid token
python /app/jwt_cli.py verify eyJhbGciOiJIUzM4NCIsInR5cCI6IkpXVCJ9...
# Output: Valid

# Verify an invalid token
python /app/jwt_cli.py verify invalid.token
# Output: Invalid: Invalid token signature

# Refresh a token
python /app/jwt_cli.py refresh eyJhbGciOiJIUzM4NCIsInR5cCI6IkpXVCJ9...
# Output: eyJhbGciOiJIUzM4NCIsInR5cCI6IkpXVCJ9...

# Revoke a token
python /app/jwt_cli.py revoke eyJhbGciOiJIUzM4NCIsInR5cCI6IkpXVCJ9...
# Output: Token revoked successfully

# Rotate keys
python /app/jwt_cli.py rotate-keys
# Output: Keys rotated successfully

# Migrate database
python /app/jwt_cli.py migrate-db
# Output: Database migrated to version 2

# Update configuration
python /app/jwt_cli.py update-config log_level DEBUG
# Output: Configuration updated: log_level = DEBUG

# Get system status
python /app/jwt_cli.py status
# Output: {"active_tokens": 1, "revoked_tokens": 0, "schema_version": 2, ...}

# Recover system
python /app/jwt_cli.py recover
# Output: Recovery completed - checked system integrity
```

## Additional Notes

- HS384 uses HMAC-SHA384 (384-bit hash) which requires a longer secret key than HS256
- Secret key should be randomly generated using `secrets.token_urlsafe()` and stored as UTF-8 text
- Database must be located at `/app/jwt.db` and contain `tokens`, `revoked_tokens`, and `schema_version` tables
- Revoked tokens must persist across CLI invocations (stored in database)
- Token verification must check signature, expiration, and revocation status
- The CLI should output tokens as single-line strings (no extra formatting)
- Status command must output valid JSON format
- All database operations must handle both schema versions (v1 and v2)
- Key rotation must maintain backward compatibility for 24 hours
- Configuration file must be valid JSON and support runtime updates

