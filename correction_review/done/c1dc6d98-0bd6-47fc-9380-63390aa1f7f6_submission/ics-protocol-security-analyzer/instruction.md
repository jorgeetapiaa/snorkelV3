# Industrial Control System Protocol Security Analysis Task

You are given a directory containing ICS protocol packet capture files at `/app/packets/`. Your task is to perform a comprehensive security analysis of industrial control system communications by parsing ICS protocol packets (Modbus, DNP3, IEC 61850, etc.) and detecting multiple categories of security vulnerabilities in critical infrastructure communications.

**Task Complexity**: This is a **hard difficulty** task that requires:
- Deep understanding of ICS protocol structures (Modbus TCP/RTU, DNP3, IEC 61850)
- Comprehensive parsing of protocol fields (function codes, device addresses, data values, command/response patterns)
- Implementation of multiple security detection algorithms
- Analysis of protocol-level security issues (encryption, authentication, access controls)
- Detection of unauthorized control commands and attack patterns
- Generation of a structured security report with risk assessments

The task involves analyzing ICS protocol packets to detect multiple categories of security vulnerabilities, including unencrypted communications, missing authentication, weak access controls, unauthorized commands, and potential industrial sabotage patterns.

## Input Directory

- `/app/packets/` - A directory containing ICS protocol packet capture files in JSON format (files with `.json` extension)

**Packet Files**: The directory contains multiple JSON files, each representing a packet capture session. Each JSON file contains an array of protocol packets with the following structure:

```json
{
  "protocol": "modbus|dnp3|iec61850",
  "packets": [
    {
      "timestamp": "2024-01-15T10:30:45.123Z",
      "source_address": "192.168.1.10",
      "destination_address": "192.168.1.20",
      "source_port": 502,
      "destination_port": 502,
      "protocol_version": "1.0",
      "function_code": 6,
      "device_address": 1,
      "register_address": 40001,
      "data_value": 100,
      "command_type": "write",
      "is_encrypted": false,
      "has_authentication": false,
      "access_level": "operator"
    }
  ]
}
```

## Task

Write a Python script that analyzes all packet capture files in the `/app/packets/` directory and detects the following ICS security vulnerability categories:

1. **Unencrypted Communications**: Identify ICS devices communicating without encryption:
   - Packets with `is_encrypted: false` flag
   - Modbus TCP packets (port 502) without TLS/encryption
   - DNP3 packets without secure authentication
   - IEC 61850 packets without encryption
   - Any protocol communication that exposes sensitive control data in plaintext

2. **Missing Authentication**: Detect critical operations without authentication:
   - Write commands (`command_type: "write"`) with `has_authentication: false`
   - Control commands (function codes that modify device state) without authentication
   - Critical function codes (Modbus: 5, 6, 15, 16; DNP3: write operations) without authentication
   - Device configuration changes without authentication

3. **Weak Access Controls**: Identify weak or missing access control mechanisms:
   - Commands with `access_level: "operator"` or `access_level: "guest"` performing write operations
   - Commands with missing or null `access_level` field
   - High-privilege operations (device configuration, firmware updates) with low access levels
   - Multiple devices accessed from the same source address with different access levels (potential privilege escalation)

4. **Unauthorized Control Commands**: Detect potentially unauthorized or suspicious control commands:
   - Write commands to critical registers (Modbus holding registers 40001-40010, coil addresses 1-10)
   - Commands with unusual data values (extreme values, negative values where not expected)
   - Rapid sequence of write commands from the same source (potential flooding attack)
   - Commands targeting multiple devices in quick succession (potential reconnaissance or attack)
   - Commands with function codes that are rarely used in normal operations

5. **Protocol-Level Security Issues**: Identify protocol-specific security vulnerabilities:
   - Modbus: Function code 43 (encapsulated interface transport) without proper validation
   - DNP3: Unsolicited responses without authentication
   - IEC 61850: GOOSE messages without encryption
   - Outdated protocol versions with known vulnerabilities
   - Protocol version mismatches between devices

6. **Attack Pattern Detection**: Identify potential industrial sabotage or attack patterns:
   - Command sequences that could cause equipment damage (rapid on/off cycles, extreme setpoints)
   - Unusual command patterns outside normal operating hours (if timestamps indicate off-hours)
   - Commands from unexpected source addresses (not in whitelist of authorized controllers)
   - Replay attack indicators (identical commands repeated with same timestamps or sequence numbers)
   - Denial of service patterns (excessive read requests, malformed packets)

## Protocol Field Extraction

For each packet, extract and analyze the following fields:

- **Protocol Type**: The ICS protocol used (modbus, dnp3, iec61850)
- **Timestamp**: Packet timestamp (ISO 8601 format)
- **Source Address**: IP address of the source device
- **Destination Address**: IP address of the destination device
- **Source Port**: Source port number
- **Destination Port**: Destination port number
- **Protocol Version**: Version of the protocol used
- **Function Code**: Protocol function code (integer)
- **Device Address**: Address of the target ICS device (integer)
- **Register Address**: Register or data point address (integer, if applicable)
- **Data Value**: Data value being written or read (integer or float)
- **Command Type**: Type of command (read, write, configuration, etc.)
- **Is Encrypted**: Whether the packet is encrypted (boolean)
- **Has Authentication**: Whether the packet has authentication (boolean)
- **Access Level**: Access level required/used (operator, engineer, admin, guest, or null)

## Security Issue Detection

For each detected security issue, record:

- **Packet File**: The filename of the packet capture file from the `/app/packets/` directory. This should be just the filename (without the directory path). The packet_file field value in the output JSON should contain only the filename portion (e.g., if the full path is `/app/packets/example.json`, the packet_file value should be "example.json").
- **Protocol Type**: The ICS protocol used (modbus, dnp3, iec61850)
- **Timestamp**: Packet timestamp (ISO 8601 format string)
- **Source Address**: IP address of the source device
- **Destination Address**: IP address of the destination device
- **Device Address**: Address of the target ICS device
- **Function Code**: Protocol function code
- **Issue Category**: One or more categories from: `unencrypted_communication`, `missing_authentication`, `weak_access_control`, `unauthorized_command`, `protocol_vulnerability`, `attack_pattern`
- **Issue Description**: A detailed description of the specific security issue detected
- **Risk Score**: An integer from 0-100 indicating the severity of the issue (calculated based on vulnerability severity)
- **Severity Level**: One of "critical", "high", "medium", "low" based on the risk score:
  - critical: risk_score >= 80
  - high: 60 <= risk_score < 80
  - medium: 40 <= risk_score < 60
  - low: risk_score < 40
- **Affected Fields**: List of packet fields that are problematic (e.g., ["is_encrypted", "has_authentication"])

## Output Format

Generate a comprehensive ICS security report in JSON format and save it to `/app/ics_security_report.json`.

The output JSON must have the following exact structure:

```json
{
  "analysis_summary": {
    "total_packet_files": <integer>,
    "total_packets": <integer>,
    "total_issues": <integer>,
    "critical_issues": <integer>,
    "high_issues": <integer>,
    "medium_issues": <integer>,
    "low_issues": <integer>,
    "protocols_analyzed": {
      "modbus": <integer>,
      "dnp3": <integer>,
      "iec61850": <integer>
    },
    "issue_categories": {
      "unencrypted_communication": <integer>,
      "missing_authentication": <integer>,
      "weak_access_control": <integer>,
      "unauthorized_command": <integer>,
      "protocol_vulnerability": <integer>,
      "attack_pattern": <integer>
    },
    "exposed_devices": [
      {
        "device_address": <integer>,
        "protocol": "<protocol_type>",
        "vulnerability_count": <integer>,
        "critical_vulnerabilities": <integer>
      }
    ]
  },
  "packets": [
    {
      "packet_file": "<filename>",
      "protocol": "<protocol_type>",
      "timestamp": "YYYY-MM-DDTHH:MM:SS.sssZ",
      "source_address": "<ip_address>",
      "destination_address": "<ip_address>",
      "source_port": <integer>,
      "destination_port": <integer>,
      "protocol_version": "<version_string>",
      "function_code": <integer>,
      "device_address": <integer>,
      "register_address": <integer_or_null>,
      "data_value": <integer_or_float_or_null>,
      "command_type": "<command_type>",
      "is_encrypted": <boolean>,
      "has_authentication": <boolean>,
      "access_level": "<access_level_or_null>",
      "security_issues": [
        {
          "category": "<issue_category>",
          "description": "<detailed_description>",
          "risk_score": <integer_0_to_100>,
          "severity": "<critical|high|medium|low>",
          "affected_fields": ["<field1>", "<field2>", ...]
        }
      ]
    }
  ],
  "recommendations": [
    "<recommendation1>",
    "<recommendation2>",
    ...
  ]
}
```

**CRITICAL REQUIREMENTS**:

1. **Absolute Paths**: Always use absolute paths. The input directory is `/app/packets/` and the output file is `/app/ics_security_report.json`.

2. **File Processing**: Process ALL `.json` files in the `/app/packets/` directory. Do not skip any files.

3. **Issue Detection**: A packet may have multiple security issues. Each issue should be listed separately in the `security_issues` array with its own category, description, risk score, and severity.

4. **Risk Score Calculation**: Calculate risk scores based on the severity of the issue:
   - Unencrypted write commands to critical registers: 90 (critical)
   - Write commands without authentication: 85 (critical)
   - Unencrypted communications: 70 (high)
   - Unauthorized control commands: 80 (critical)
   - Weak access controls (guest/operator performing writes): 75 (high)
   - Protocol vulnerabilities: 65 (high)
   - Attack patterns: 85 (critical)
   - Missing authentication on read commands: 40 (medium)
   - Other issues: Calculate based on severity

5. **Exposed Devices**: The `exposed_devices` array should list all unique device addresses that have at least one security issue, along with their vulnerability counts. **CRITICAL**: For each unique combination of `device_address` and `protocol`, the `vulnerability_count` field must represent the total number of security issues across ALL packets for that device. This means you must sum all security issues from all packets that have the same `device_address` and `protocol` combination. The `critical_vulnerabilities` field should similarly sum all critical severity issues across all packets for that device. Each device is uniquely identified by the combination of `device_address` and `protocol`, so the same device address with different protocols should appear as separate entries in the `exposed_devices` array.

6. **Recommendations**: Generate at least 3 recommendations in the recommendations array. These should be general recommendations for securing ICS communications based on the issues found.

7. **Timestamp Format**: All timestamps must be in ISO 8601 format (YYYY-MM-DDTHH:MM:SS.sssZ).

8. **Empty Arrays**: If a packet has no security issues, the `security_issues` array should be an empty list `[]`, not null or missing.

9. **Null Values**: Use `null` (JSON null) for optional fields that are not present in the packet data (e.g., `register_address`, `data_value`, `access_level`).

10. **Protocol Version**: Extract protocol version as a string. If not present in the packet, use "unknown".

## Test Cases

Your solution will be tested against the following scenarios:

1. **Test Case 1**: Packets with `is_encrypted: false` must be detected and flagged with category `unencrypted_communication`.

2. **Test Case 2**: Write commands (`command_type: "write"`) with `has_authentication: false` must be detected and flagged with category `missing_authentication`.

3. **Test Case 3**: Write commands with `access_level: "operator"` or `access_level: "guest"` must be detected and flagged with category `weak_access_control`.

4. **Test Case 4**: Write commands to critical registers (Modbus holding registers 40001-40010) must be detected and flagged with category `unauthorized_command`.

5. **Test Case 5**: Packets with outdated protocol versions must be detected and flagged with category `protocol_vulnerability`.

6. **Test Case 6**: Rapid sequences of write commands from the same source must be detected and flagged with category `attack_pattern`.

7. **Test Case 7**: The output JSON must have the exact structure specified above, with all required fields present.

8. **Test Case 8**: All packets in the input files must be processed and included in the output, even if they have no security issues.

9. **Test Case 9**: The `exposed_devices` array must list all devices with vulnerabilities, with correct vulnerability counts.

10. **Test Case 10**: All three protocol types (modbus, dnp3, iec61850) should be properly handled and analyzed.

11. **Test Case 11**: Packets with missing or null `access_level` performing write operations must be flagged.

12. **Test Case 12**: Commands from unexpected source addresses (not matching expected controller patterns) should be flagged as potential attack patterns.

## Implementation Notes

- Use Python's `json` library to parse packet capture files
- Validate all required fields are present in each packet
- Handle missing or null fields gracefully (use null in JSON output)
- Calculate risk scores based on the combination of vulnerability factors
- Track device addresses across all packets to build the exposed_devices list. For each unique combination of device_address and protocol, sum all security issues from all packets to calculate the total vulnerability_count and critical_vulnerabilities count.
- Analyze command sequences to detect attack patterns
- Ensure proper error handling for malformed JSON files (skip with a log message, but continue processing)
- For attack pattern detection, analyze temporal patterns (timestamps) and command sequences

## Example Packet Analysis

For a packet with:
- Protocol: modbus
- Function code: 6 (write single register)
- Device address: 1
- Register address: 40001 (critical register)
- Command type: write
- Is encrypted: false
- Has authentication: false
- Access level: operator

The security issues would be:
1. `unencrypted_communication` - Packet is not encrypted (risk_score: 70, severity: high)
2. `missing_authentication` - Write command lacks authentication (risk_score: 85, severity: critical)
3. `weak_access_control` - Operator-level access performing write operation (risk_score: 75, severity: high)
4. `unauthorized_command` - Write to critical register 40001 (risk_score: 90, severity: critical)

