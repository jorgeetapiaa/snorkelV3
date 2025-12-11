## MQTT Topic Access Control System

Implement an ACL validation server that validates MQTT operations (CONNECT, PUBLISH, SUBSCRIBE) in real-time.

**Core Requirements:**

**1. File Creation:**

- **MUST create `/app/acl_server.py`** - This file must exist before tests run
- Use heredoc: `cat > /app/acl_server.py << 'EOF'` followed by your Python code and `EOF` on a new line

**2. Reference Structure:**

- A skeleton file `acl_server.py` is provided in the task directory as a structural reference
- The skeleton shows expected class structure and method signatures
- All methods in the skeleton raise `NotImplementedError` and must be fully implemented
- **Important:** The skeleton file is NOT copied into the Docker container
- Use the skeleton only as a reference for understanding the expected structure
- All business logic, protocol parsing, and validation must be implemented by you

**3. Server Requirements:**

- TCP server on port 1884 for validation requests
- HTTP server on port 8080 for ACL updates
- Both servers must run concurrently

**4. Data Loading:**

- Load ACL configuration from `/app/data/acl.yaml` at startup
- Handle missing or invalid YAML files gracefully

**5. Logging:**

- Log all decisions to `/app/output/acl.log`
- Log format: `[YYYY-MM-DD HH:MM:SS.mmm] [OPERATION] username=<user> topic=<topic> result=<allowed|denied> reason=<reason>`
- **OPERATION** must be one of: `VALIDATE_CONNECT`, `VALIDATE_PUBLISH`, or `VALIDATE_SUBSCRIBE` (matching the request type)
- For CONNECT operations, `topic=` may be empty or omitted

**6. Performance:**

- Handle concurrent requests (50+ connections)
- Validation must complete in less than 10ms per request under normal load

### TCP Protocol (Port 1884)

Binary protocol with MQTT-style encoding:

- Message format: `[Type (1 byte)] [Remaining Length (1-4 bytes)] [Payload]`
- Strings: UTF-8 encoded with 2-byte big-endian length prefix
- Remaining length: MQTT variable-length encoding (supports 1-4 bytes for lengths up to 268,435,455)

**Request Types and Responses:**

**Validation Requests:**

- **`0x01` VALIDATE_CONNECT**

  - Request payload: `[username (string)] [client_id (string)]`
  - Response: `[0x81] [0x01] [0x00=allowed|0x01=denied]`
  - Purpose: Validate if a user is allowed to connect to the MQTT broker
  - Log operation: `VALIDATE_CONNECT`

- **`0x02` VALIDATE_PUBLISH**

  - Request payload: `[username (string)] [topic (string)]`
  - Response: `[0x82] [0x01] [0x00=allowed|0x01=denied]`
  - Purpose: Validate if a user has write permission to publish to a topic
  - Log operation: `VALIDATE_PUBLISH`

- **`0x03` VALIDATE_SUBSCRIBE**
  - Request payload: `[username (string)] [topic_filter (string)]`
  - Response: `[0x83] [0x01] [0x00=allowed|0x01=denied]`
  - Purpose: Validate if a user has read permission to subscribe to a topic filter
  - Log operation: `VALIDATE_SUBSCRIBE`

**ACL Update Requests:**

- **`0x04` ACL_UPDATE**
  - Request payload: `[update_type (1 byte)] [json_data (string)]`
    - `json_data` is encoded as a UTF-8 string with 2-byte length prefix
  - Response: `[0x84] [0x01] [0x00=success|0x01=error]`
  - Purpose: Dynamically modify ACL configuration at runtime
  - See "ACL_UPDATE Types" section below for detailed operation types
  - Note: ACL_UPDATE operations do not generate log entries (only validation operations are logged)

**ACL_UPDATE Types (0x04):**

The ACL_UPDATE message type allows dynamic modification of the ACL configuration at runtime. The `update_type` byte determines the operation:

- **`0x01` - Add permission**: Add or update a permission for a user

  - JSON: `{"username": "...", "permission": {"topic": "...", "read": bool, "write": bool}}`
  - Behavior: If the user doesn't exist, return error. If permission already exists, update it (most permissive wins).
  - Response: `[0x84] [0x01] [0x00=success|0x01=error]`

- **`0x02` - Remove permission**: Remove a specific permission from a user

  - JSON: `{"username": "...", "permission": {"topic": "...", "read": bool, "write": bool}}`
  - Behavior: Exact match required (topic, read, write must all match). If user or permission doesn't exist, return error.
  - Response: `[0x84] [0x01] [0x00=success|0x01=error]`

- **`0x03` - Add user**: Create a new user

  - JSON: `{"username": "...", "groups": [...], "permissions": [...]}`
  - Behavior: If user already exists, return error. Groups must exist (or be created first). Permissions are added as specified.
  - Response: `[0x84] [0x01] [0x00=success|0x01=error]`

- **`0x04` - Remove user**: Delete a user and all their permissions

  - JSON: `{"username": "..."}`
  - Behavior: If user doesn't exist, return error. Automatically removes user from all groups.
  - Response: `[0x84] [0x01] [0x00=success|0x01=error]`

- **`0x05` - Add group**: Create a new group

  - JSON: `{"name": "...", "permissions": [...]}`
  - Behavior: If group already exists, return error. Permissions are added to the group.
  - Response: `[0x84] [0x01] [0x00=success|0x01=error]`

- **`0x06` - Remove group**: Delete a group and revoke all group permissions

  - JSON: `{"name": "..."}`
  - Behavior: If group doesn't exist, return error. Automatically removes all users from the group and revokes their group-based permissions.
  - Response: `[0x84] [0x01] [0x00=success|0x01=error]`

- **`0x07` - Add user to group**: Add a user to a group (idempotent)

  - JSON: `{"username": "...", "group": "..."}`
  - Behavior: If user or group doesn't exist, return error. If user is already in the group, succeed (idempotent).
  - Response: `[0x84] [0x01] [0x00=success|0x01=error]`

- **`0x08` - Remove user from group**: Remove a user from a group (idempotent)
  - JSON: `{"username": "...", "group": "..."}`
  - Behavior: If user or group doesn't exist, return error. If user is not in the group but both exist, succeed (idempotent).
  - Response: `[0x84] [0x01] [0x00=success|0x01=error]`

**Implementation Requirements for ACL_UPDATE:**

- All ACL_UPDATE operations must be thread-safe and immediately affect subsequent validation requests
- Invalid JSON, missing required fields, or type mismatches must return error (`0x01`)
- Operations must maintain consistency: e.g., removing a group must update all users' effective permissions
- The same business logic applies to both TCP ACL_UPDATE and HTTP API endpoints

**Connection Handling:**

- Handle multiple requests per TCP connection
- Keep connection open until client closes
- Each request/response pair is independent
- Server must handle concurrent connections from multiple clients
- Thread-safe implementation required for ACL updates during active validations

### HTTP API (Port 8080)

The HTTP API provides RESTful endpoints for ACL management. All operations are equivalent to their TCP ACL_UPDATE counterparts but use HTTP semantics.

**Response Format:**

- Success: `{"status": "success"}` with HTTP status 200
- Error: `{"status": "error", "message": "error description"}` with appropriate HTTP status code (400/404/409)

**Note:** HTTP API operations use the same business logic as TCP ACL_UPDATE operations. The implementation should share the core ACL modification code between both interfaces.

- `POST /api/acl/permissions` - Add/update permission
  ```json
  {"username": "...", "permission": {"topic": "...", "read": bool, "write": bool}}
  ```
- `DELETE /api/acl/permissions/:username/:topic?read=<bool>&write=<bool>` - Remove permission (exact match, idempotent)
- `POST /api/acl/users` - Add user (error if exists)
  ```json
  {"username": "...", "groups": [...], "permissions": [...]}
  ```
- `DELETE /api/acl/users/:username` - Remove user (error if doesn't exist)
- `POST /api/acl/groups` - Add group (error if exists)
  ```json
  {"name": "...", "permissions": [...]}
  ```
- `DELETE /api/acl/groups/:name` - Remove group (error if doesn't exist). Automatically removes all users from the group and revokes their group permissions.
- `POST /api/acl/users/:username/groups` - Add user to group (idempotent, error if user/group doesn't exist)
  ```json
  { "group": "..." }
  ```
- `DELETE /api/acl/users/:username/groups/:group` - Remove user from group (idempotent if both exist, error if user/group doesn't exist)

### ACL Configuration

Load from `/app/data/acl.yaml` at startup. Example structure:

```yaml
users:
  - username: "alice"
    groups: ["developers", "sensors"]
    permissions:
      - topic: "sensors/temperature"
        read: true
        write: false
      - topic: "sensors/+/data"
        read: true
        write: true
      - topic: "devices/#"
        read: true
        write: false
  - username: "bob"
    groups: ["operators"]
    permissions:
      - topic: "devices/#"
        read: true
        write: true
groups:
  - name: "developers"
    permissions:
      - topic: "dev/#"
        read: true
        write: true
  - name: "sensors"
    permissions:
      - topic: "sensors/#"
        read: true
        write: false
  - name: "operators"
    permissions:
      - topic: "devices/#"
        read: true
        write: true
```

### Permission Resolution

- User's effective permissions = union of direct permissions + all group permissions
- Topic matching supports MQTT wildcards: `+` (single level), `#` (multi-level, end only)
- Most permissive wins: if any matching permission has `read: true` → read allowed; if any has `write: true` → write allowed
- CONNECT: allowed if user exists
- PUBLISH: requires `write: true` on matching permission
- SUBSCRIBE: requires `read: true` on matching permission

### Logging

**Log Format:**

```
[YYYY-MM-DD HH:MM:SS.mmm] [OPERATION] username=<user> topic=<topic> result=<allowed|denied> reason=<reason>
```

**OPERATION Values:**

- `VALIDATE_CONNECT` - for CONNECT validation requests (type 0x01)
- `VALIDATE_PUBLISH` - for PUBLISH validation requests (type 0x02)
- `VALIDATE_SUBSCRIBE` - for SUBSCRIBE validation requests (type 0x03)

**Topic Field:**

- For CONNECT operations: `topic=` may be empty or omitted (e.g., `username=alice topic= result=allowed`)
- For PUBLISH/SUBSCRIBE operations: `topic=` must contain the actual topic string

**Reason Values:**

- **CONNECT operations:**
  - `user_exists` - user is found in ACL, connection allowed
  - `user_not_found` - user doesn't exist, connection denied
- **PUBLISH operations:**
  - `write_permission` - user has write permission for the topic, publish allowed
  - `no_write_permission` - user lacks write permission, publish denied
  - `no_permissions` - user has no permissions at all
  - `no_matching_permission` - user has permissions but none match the topic
- **SUBSCRIBE operations:**
  - `read_permission` - user has read permission for the topic, subscribe allowed
  - `no_read_permission` - user lacks read permission, subscribe denied
  - `no_permissions` - user has no permissions at all
  - `no_matching_permission` - user has permissions but none match the topic

**Example Log Entries:**

```
[2024-01-15 10:30:45.123] [VALIDATE_CONNECT] username=alice topic= result=allowed reason=user_exists
[2024-01-15 10:30:46.456] [VALIDATE_PUBLISH] username=alice topic=sensors/temperature result=denied reason=no_write_permission
[2024-01-15 10:30:47.789] [VALIDATE_SUBSCRIBE] username=alice topic=sensors/temperature result=allowed reason=read_permission
```

### Error Handling

**TCP Protocol Errors:**

- Invalid message format, malformed packets: connection may be closed or error response sent
- ACL_UPDATE errors: return `[0x84] [0x01] [0x01]` with error code 0x01
- ACL_UPDATE success: return `[0x84] [0x01] [0x00]` with success code 0x00

**HTTP API Errors:**

- Status codes:
  - `400 Bad Request`: Invalid JSON, missing required fields, or invalid data format
  - `404 Not Found`: Resource (user/group) doesn't exist when required
  - `409 Conflict`: Resource already exists when creating (duplicate user/group)
- Response format: `{"status": "error", "message": "error description"}`

**Common Error Conditions:**

- Invalid JSON or missing required fields: return error
- Duplicate users/groups on creation: return error (409 for HTTP, 0x01 for TCP)
- Non-existent resources on removal: return error (404 for HTTP, 0x01 for TCP)
- Invalid topic patterns (malformed wildcards): treat as literal topic string
- Missing YAML file at startup: start with empty ACL, allow dynamic additions via API

### Implementation Notes

**File Requirements:**

- The server script `/app/acl_server.py` must be created and executable before tests run
- The server will be started by the test suite automatically
- The log file `/app/output/acl.log` will be created automatically (ensure directory exists or create it)

**Implementation Architecture:**

- TCP server (port 1884) and HTTP server (port 8080) must run concurrently
- Use threading or async I/O to handle concurrent connections
- ACL data structure must be thread-safe (use locks or thread-safe data structures)
- ACL updates (TCP ACL_UPDATE or HTTP API) must immediately affect subsequent validation requests

**Key Implementation Points:**

1. **ACL Data Structure**: Maintain users, groups, and permissions in memory with thread-safe access
2. **Permission Resolution**: Combine user's direct permissions with all group permissions, apply most-permissive rule
3. **Topic Matching**: Implement MQTT wildcard matching (`+` for single-level, `#` for multi-level)
4. **Protocol Parsing**: Correctly parse MQTT-style variable-length encoding and string encoding
5. **Logging**: Every validation request (CONNECT, PUBLISH, SUBSCRIBE) must generate a log entry with correct format
6. **Error Handling**: Gracefully handle malformed requests, missing files, and invalid data

**Testing Considerations:**

- Tests verify both functional correctness and log format compliance
- All validation operations must be logged with correct operation names and reason values
- TCP ACL_UPDATE operations must work identically to HTTP API operations
- Server must handle missing or invalid YAML files at startup without crashing
