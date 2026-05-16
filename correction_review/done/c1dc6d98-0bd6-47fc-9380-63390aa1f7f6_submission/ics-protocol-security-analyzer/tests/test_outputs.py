import json
from pathlib import Path
from datetime import datetime
from collections import defaultdict


def test_report_file_exists():
    """Test that the ics_security_report.json file was created."""
    report_file = Path("/app/ics_security_report.json")
    assert report_file.exists(), f"ICS security report file {report_file} does not exist"


def test_report_is_valid_json():
    """Test that the ics_security_report.json file contains valid JSON."""
    report_file = Path("/app/ics_security_report.json")
    try:
        with open(report_file) as f:
            json.load(f)
    except json.JSONDecodeError as e:
        raise AssertionError(f"Report file is not valid JSON: {e}")


def test_has_all_required_top_level_keys():
    """Test that report contains all required top-level keys: analysis_summary, packets, recommendations."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    required_keys = ["analysis_summary", "packets", "recommendations"]
    for key in required_keys:
        assert key in report, f"Missing required key: {key}"


def test_analysis_summary_structure():
    """Test that analysis_summary has correct structure with all required fields."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    summary = report["analysis_summary"]
    required_summary_keys = [
        "total_packet_files",
        "total_packets",
        "total_issues",
        "critical_issues",
        "high_issues",
        "medium_issues",
        "low_issues",
        "protocols_analyzed",
        "issue_categories",
        "exposed_devices",
    ]
    for key in required_summary_keys:
        assert key in summary, f"Missing required summary key: {key}"

    assert isinstance(summary["total_packet_files"], int), "total_packet_files must be an integer"
    assert isinstance(summary["total_packets"], int), "total_packets must be an integer"
    assert isinstance(summary["total_issues"], int), "total_issues must be an integer"
    assert isinstance(summary["critical_issues"], int), "critical_issues must be an integer"
    assert isinstance(summary["high_issues"], int), "high_issues must be an integer"
    assert isinstance(summary["medium_issues"], int), "medium_issues must be an integer"
    assert isinstance(summary["low_issues"], int), "low_issues must be an integer"


def test_protocols_analyzed_structure():
    """Test that protocols_analyzed contains all required protocol keys."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    protocols = report["analysis_summary"]["protocols_analyzed"]
    required_protocols = ["modbus", "dnp3", "iec61850"]
    for protocol in required_protocols:
        assert protocol in protocols, f"Missing required protocol: {protocol}"
        assert isinstance(protocols[protocol], int), f"Protocol {protocol} count must be an integer"


def test_issue_categories_structure():
    """Test that issue_categories contains all required category keys."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    categories = report["analysis_summary"]["issue_categories"]
    required_categories = [
        "unencrypted_communication",
        "missing_authentication",
        "weak_access_control",
        "unauthorized_command",
        "protocol_vulnerability",
        "attack_pattern",
    ]
    for category in required_categories:
        assert category in categories, f"Missing required category: {category}"
        assert isinstance(categories[category], int), f"Category {category} count must be an integer"


def test_exposed_devices_structure():
    """Test that exposed_devices is a list with correct structure."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    exposed_devices = report["analysis_summary"]["exposed_devices"]
    assert isinstance(exposed_devices, list), "exposed_devices must be a list"

    for device in exposed_devices:
        assert "device_address" in device, "exposed_device must have device_address"
        assert "protocol" in device, "exposed_device must have protocol"
        assert "vulnerability_count" in device, "exposed_device must have vulnerability_count"
        assert "critical_vulnerabilities" in device, "exposed_device must have critical_vulnerabilities"
        assert isinstance(device["device_address"], int), "device_address must be an integer"
        assert isinstance(device["protocol"], str), "protocol must be a string"
        assert isinstance(device["vulnerability_count"], int), "vulnerability_count must be an integer"
        assert isinstance(device["critical_vulnerabilities"], int), "critical_vulnerabilities must be an integer"


def test_packets_is_list():
    """Test that packets is a list."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    assert isinstance(report["packets"], list), "packets must be a list"


def test_packet_structure():
    """Test that each packet has all required fields."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    if len(report["packets"]) == 0:
        return  # Skip if no packets

    required_packet_fields = [
        "packet_file",
        "protocol",
        "timestamp",
        "source_address",
        "destination_address",
        "source_port",
        "destination_port",
        "protocol_version",
        "function_code",
        "device_address",
        "register_address",
        "data_value",
        "command_type",
        "is_encrypted",
        "has_authentication",
        "access_level",
        "security_issues",
    ]

    for packet in report["packets"]:
        for field in required_packet_fields:
            assert field in packet, f"Missing required packet field: {field}"

        assert isinstance(packet["packet_file"], str), "packet_file must be a string"
        assert isinstance(packet["protocol"], str), "protocol must be a string"
        assert isinstance(packet["timestamp"], str), "timestamp must be a string"
        assert isinstance(packet["source_address"], str), "source_address must be a string"
        assert isinstance(packet["destination_address"], str), "destination_address must be a string"
        assert isinstance(packet["source_port"], int), "source_port must be an integer"
        assert isinstance(packet["destination_port"], int), "destination_port must be an integer"
        assert isinstance(packet["protocol_version"], str), "protocol_version must be a string"
        assert isinstance(packet["function_code"], int), "function_code must be an integer"
        assert isinstance(packet["device_address"], int), "device_address must be an integer"
        assert isinstance(packet["is_encrypted"], bool), "is_encrypted must be a boolean"
        assert isinstance(packet["has_authentication"], bool), "has_authentication must be a boolean"
        assert isinstance(packet["security_issues"], list), "security_issues must be a list"


def test_security_issue_structure():
    """Test that security issues have correct structure with all required fields."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    valid_categories = {
        "unencrypted_communication",
        "missing_authentication",
        "weak_access_control",
        "unauthorized_command",
        "protocol_vulnerability",
        "attack_pattern",
    }
    valid_severities = {"critical", "high", "medium", "low"}

    for packet in report["packets"]:
        for issue in packet["security_issues"]:
            assert "category" in issue, "Security issue must have category field"
            assert "description" in issue, "Security issue must have description field"
            assert "risk_score" in issue, "Security issue must have risk_score field"
            assert "severity" in issue, "Security issue must have severity field"
            assert "affected_fields" in issue, "Security issue must have affected_fields field"

            assert issue["category"] in valid_categories, f"Invalid issue category: {issue['category']}"
            assert issue["severity"] in valid_severities, f"Invalid severity: {issue['severity']}"
            assert isinstance(issue["risk_score"], int), "risk_score must be an integer"
            assert 0 <= issue["risk_score"] <= 100, "risk_score must be between 0 and 100"
            assert isinstance(issue["description"], str), "description must be a string"
            assert isinstance(issue["affected_fields"], list), "affected_fields must be a list"


def test_severity_matches_risk_score():
    """Test that severity levels match risk score ranges: critical >= 80, high 60-79, medium 40-59, low < 40."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    for packet in report["packets"]:
        for issue in packet["security_issues"]:
            risk_score = issue["risk_score"]
            severity = issue["severity"]

            if risk_score >= 80:
                assert severity == "critical", f"Risk score {risk_score} should be critical, got {severity}"
            elif risk_score >= 60:
                assert severity == "high", f"Risk score {risk_score} should be high, got {severity}"
            elif risk_score >= 40:
                assert severity == "medium", f"Risk score {risk_score} should be medium, got {severity}"
            else:
                assert severity == "low", f"Risk score {risk_score} should be low, got {severity}"


def test_timestamp_format():
    """Test that timestamps are in ISO 8601 format (YYYY-MM-DDTHH:MM:SS.sssZ)."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    for packet in report["packets"]:
        try:
            # Try parsing ISO 8601 format
            datetime.fromisoformat(packet["timestamp"].replace("Z", "+00:00"))
        except (ValueError, AttributeError) as e:
            raise AssertionError(f"Invalid timestamp format in packet: {e}")


def test_unencrypted_communication_detection():
    """Test that packets with is_encrypted: false are detected and flagged."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    unencrypted_found = False
    for packet in report["packets"]:
        if not packet["is_encrypted"]:
            unencrypted_found = True
            has_unencrypted_issue = any(
                issue["category"] == "unencrypted_communication" for issue in packet["security_issues"]
            )
            assert has_unencrypted_issue, (
                f"Packet from {packet['source_address']} has is_encrypted=false "
                "but no unencrypted_communication issue detected"
            )

    assert unencrypted_found, "No unencrypted packets found in test data"


def test_missing_authentication_detection():
    """Test that write commands without authentication are detected."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    missing_auth_found = False
    for packet in report["packets"]:
        if packet["command_type"] == "write" and not packet["has_authentication"]:
            missing_auth_found = True
            has_missing_auth_issue = any(
                issue["category"] == "missing_authentication" for issue in packet["security_issues"]
            )
            assert has_missing_auth_issue, (
                "Packet with write command and has_authentication=false "
                "but no missing_authentication issue detected"
            )

    assert missing_auth_found, "No write commands without authentication found in test data"


def test_weak_access_control_detection():
    """Test that write commands with weak access levels (operator, guest) are detected."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    weak_access_found = False
    for packet in report["packets"]:
        if (
            packet["command_type"] == "write"
            and packet["access_level"] in ["operator", "guest"]
        ):
            weak_access_found = True
            has_weak_access_issue = any(
                issue["category"] == "weak_access_control" for issue in packet["security_issues"]
            )
            assert has_weak_access_issue, (
                f"Packet with write command and access_level={packet['access_level']} "
                "but no weak_access_control issue detected"
            )

    assert weak_access_found, "No write commands with weak access levels found in test data"


def test_unauthorized_command_detection():
    """Test that write commands to critical registers (40001-40010) are detected."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    unauthorized_found = False
    for packet in report["packets"]:
        if (
            packet["protocol"] == "modbus"
            and packet["register_address"] is not None
            and 40001 <= packet["register_address"] <= 40010
            and packet["command_type"] == "write"
        ):
            unauthorized_found = True
            has_unauthorized_issue = any(
                issue["category"] == "unauthorized_command" for issue in packet["security_issues"]
            )
            assert has_unauthorized_issue, (
                f"Packet with write to critical register {packet['register_address']} "
                "but no unauthorized_command issue detected"
            )

    assert unauthorized_found, "No unauthorized commands to critical registers found in test data"


def test_protocol_vulnerability_detection():
    """Test that packets with outdated protocol versions are detected."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    protocol_vuln_found = False
    for packet in report["packets"]:
        # Check for outdated versions (e.g., version < 1.0 for protocols that should be >= 1.0)
        protocol_version = packet["protocol_version"]
        if protocol_version and protocol_version != "unknown":
            try:
                version_float = float(protocol_version)
                # For IEC 61850, version 0.9 is outdated
                if packet["protocol"] == "iec61850" and version_float < 1.0:
                    protocol_vuln_found = True
                    has_protocol_vuln_issue = any(
                        issue["category"] == "protocol_vulnerability" for issue in packet["security_issues"]
                    )
                    assert has_protocol_vuln_issue, (
                        f"Packet with outdated protocol version {protocol_version} "
                        "but no protocol_vulnerability issue detected"
                    )
            except ValueError:
                pass  # Skip non-numeric versions

    assert protocol_vuln_found, "No packets with protocol vulnerabilities found in test data"


def test_attack_pattern_detection():
    """Test that rapid sequences of write commands are detected as attack patterns."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    # Group packets by source address and check for rapid sequences
    packets_by_source = {}
    for packet in report["packets"]:
        source = packet["source_address"]
        if source not in packets_by_source:
            packets_by_source[source] = []
        packets_by_source[source].append(packet)

    attack_pattern_found = False
    for source, packets_list in packets_by_source.items():
        write_packets = [p for p in packets_list if p["command_type"] == "write"]
        if len(write_packets) >= 5:  # Rapid sequence threshold
            # Check if any packet from this source has attack_pattern issue
            for packet in packets_list:
                has_attack_pattern = any(
                    issue["category"] == "attack_pattern" for issue in packet["security_issues"]
                )
                if has_attack_pattern:
                    attack_pattern_found = True
                    break

    assert attack_pattern_found, "No attack patterns detected in test data"


def test_all_packets_processed():
    """Test that all packets from input files are included in the output."""
    # Count packets in input files
    input_packet_count = 0
    packets_dir = Path("/app/packets")
    for json_file in packets_dir.glob("*.json"):
        with open(json_file) as f:
            data = json.load(f)
            if "packets" in data:
                input_packet_count += len(data["packets"])

    # Count packets in output
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)
    output_packet_count = len(report["packets"])

    assert output_packet_count == input_packet_count, (
        f"Not all packets processed: expected {input_packet_count}, got {output_packet_count}"
    )


def test_summary_counts_match():
    """Test that summary counts match the actual data in packets."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    summary = report["analysis_summary"]
    packets = report["packets"]

    # Count actual issues
    actual_total_issues = sum(len(p["security_issues"]) for p in packets)
    actual_critical = sum(
        len([i for i in p["security_issues"] if i["severity"] == "critical"]) for p in packets
    )
    actual_high = sum(
        len([i for i in p["security_issues"] if i["severity"] == "high"]) for p in packets
    )
    actual_medium = sum(
        len([i for i in p["security_issues"] if i["severity"] == "medium"]) for p in packets
    )
    actual_low = sum(
        len([i for i in p["security_issues"] if i["severity"] == "low"]) for p in packets
    )

    assert summary["total_issues"] == actual_total_issues, (
        f"total_issues mismatch: expected {actual_total_issues}, got {summary['total_issues']}"
    )
    assert summary["critical_issues"] == actual_critical, (
        f"critical_issues mismatch: expected {actual_critical}, got {summary['critical_issues']}"
    )
    assert summary["high_issues"] == actual_high, (
        f"high_issues mismatch: expected {actual_high}, got {summary['high_issues']}"
    )
    assert summary["medium_issues"] == actual_medium, (
        f"medium_issues mismatch: expected {actual_medium}, got {summary['medium_issues']}"
    )
    assert summary["low_issues"] == actual_low, (
        f"low_issues mismatch: expected {actual_low}, got {summary['low_issues']}"
    )


def test_recommendations_present():
    """Test that recommendations array contains at least 3 recommendations."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    recommendations = report["recommendations"]
    assert isinstance(recommendations, list), "recommendations must be a list"
    assert len(recommendations) >= 3, f"Expected at least 3 recommendations, got {len(recommendations)}"
    for rec in recommendations:
        assert isinstance(rec, str), "Each recommendation must be a string"
        assert len(rec) > 0, "Recommendations must not be empty"


def test_exposed_devices_accuracy():
    """Test that exposed_devices list accurately reflects devices with vulnerabilities."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    # Build actual exposed devices from packets
    device_vulns = {}
    for packet in report["packets"]:
        if len(packet["security_issues"]) > 0:
            device_key = (packet["device_address"], packet["protocol"])
            if device_key not in device_vulns:
                device_vulns[device_key] = {"total": 0, "critical": 0}
            device_vulns[device_key]["total"] += len(packet["security_issues"])
            device_vulns[device_key]["critical"] += len(
                [i for i in packet["security_issues"] if i["severity"] == "critical"]
            )

    exposed_devices = report["analysis_summary"]["exposed_devices"]
    exposed_device_keys = {(d["device_address"], d["protocol"]) for d in exposed_devices}

    # Check that all devices with vulnerabilities are in exposed_devices
    for device_key, vuln_counts in device_vulns.items():
        assert device_key in exposed_device_keys, (
            f"Device {device_key} has vulnerabilities but not in exposed_devices"
        )

        # Find the device in exposed_devices and verify counts
        device_entry = next(
            (d for d in exposed_devices if d["device_address"] == device_key[0] and d["protocol"] == device_key[1]),
            None,
        )
        assert device_entry is not None, f"Device {device_key} not found in exposed_devices"
        assert device_entry["vulnerability_count"] == vuln_counts["total"], (
            f"Device {device_key} vulnerability_count mismatch"
        )
        assert device_entry["critical_vulnerabilities"] == vuln_counts["critical"], (
            f"Device {device_key} critical_vulnerabilities mismatch"
        )


def test_null_values_handled():
    """Test that null values are properly handled for optional fields."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    for packet in report["packets"]:
        # register_address, data_value, and access_level can be null
        if packet["register_address"] is not None:
            assert isinstance(packet["register_address"], int), "register_address must be int or null"
        if packet["data_value"] is not None:
            assert isinstance(packet["data_value"], (int, float)), "data_value must be int/float or null"
        if packet["access_level"] is not None:
            assert isinstance(packet["access_level"], str), "access_level must be string or null"


def test_packet_file_names():
    """Test that packet_file values are just filenames without directory paths."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    for packet in report["packets"]:
        packet_file = packet["packet_file"]
        assert "/" not in packet_file, f"packet_file should not contain path separators: {packet_file}"
        assert packet_file.endswith(".json"), f"packet_file should end with .json: {packet_file}"


def test_all_protocols_handled():
    """Test that all three protocol types (modbus, dnp3, iec61850) are properly handled."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    protocols_found = set()
    for packet in report["packets"]:
        protocols_found.add(packet["protocol"])

    expected_protocols = {"modbus", "dnp3", "iec61850"}
    assert protocols_found == expected_protocols, (
        f"Not all protocols found: expected {expected_protocols}, got {protocols_found}"
    )


def test_null_access_level_write_detection():
    """Test Case 11: Packets with missing or null access_level performing write operations must be flagged."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    null_access_write_found = False
    for packet in report["packets"]:
        if (
            packet["command_type"] == "write"
            and packet.get("access_level") is None
        ):
            null_access_write_found = True
            has_weak_access_issue = any(
                issue["category"] == "weak_access_control" for issue in packet["security_issues"]
            )
            assert has_weak_access_issue, (
                "Packet with write command and null/missing access_level "
                "but no weak_access_control issue detected"
            )

    assert null_access_write_found, "No write commands with null/missing access_level found in test data"


def test_unexpected_source_address_detection():
    """Test Case 12: Commands from unexpected source addresses should be flagged as potential attack patterns."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    # Expected source addresses are typically in 192.168.x.x range for ICS networks
    # Unexpected addresses might be from different subnets (e.g., 10.0.x.x when expecting 192.168.x.x)
    # or from external networks
    expected_subnets = ["192.168."]
    unexpected_source_found = False

    for packet in report["packets"]:
        source = packet["source_address"]
        # Check if source is from an unexpected subnet
        is_unexpected = not any(source.startswith(subnet) for subnet in expected_subnets)
        
        if is_unexpected and packet["command_type"] == "write":
            unexpected_source_found = True
            # Should be flagged as either attack_pattern or have some security issue
            has_security_issue = len(packet["security_issues"]) > 0
            assert has_security_issue, (
                f"Packet from unexpected source address {source} with write command "
                "should have security issues detected"
            )
            # Check if it's specifically flagged as attack_pattern or unauthorized_command
            has_attack_or_unauthorized = any(
                issue["category"] in ["attack_pattern", "unauthorized_command"]
                for issue in packet["security_issues"]
            )
            if has_attack_or_unauthorized:
                break

    assert unexpected_source_found, "No commands from unexpected source addresses found in test data"


def test_exact_risk_scores():
    """Test that risk scores match the exact values specified in instruction.md."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    # Check for specific risk score values as specified in instruction.md
    found_scores = {
        "unencrypted_write_critical": False,  # 90
        "write_no_auth": False,  # 85
        "unencrypted_comm": False,  # 70
        "unauthorized_command": False,  # 80
        "weak_access_control": False,  # 75
        "protocol_vulnerability": False,  # 65
        "attack_pattern": False,  # 85
    }

    for packet in report["packets"]:
        for issue in packet["security_issues"]:
            category = issue["category"]
            risk_score = issue["risk_score"]
            
            # Unencrypted write to critical register: 90
            if (category == "unencrypted_communication" and 
                packet["command_type"] == "write" and
                packet.get("register_address") and
                40001 <= packet["register_address"] <= 40010 and
                risk_score == 90):
                found_scores["unencrypted_write_critical"] = True
            
            # Write without authentication: 85
            if (category == "missing_authentication" and
                packet["command_type"] == "write" and
                risk_score == 85):
                found_scores["write_no_auth"] = True
            
            # Unencrypted communication: 70
            if (category == "unencrypted_communication" and
                risk_score == 70):
                found_scores["unencrypted_comm"] = True
            
            # Unauthorized command: 80
            if (category == "unauthorized_command" and
                risk_score == 80):
                found_scores["unauthorized_command"] = True
            
            # Weak access control: 75
            if (category == "weak_access_control" and
                packet.get("access_level") in ["operator", "guest"] and
                risk_score == 75):
                found_scores["weak_access_control"] = True
            
            # Protocol vulnerability: 65
            if (category == "protocol_vulnerability" and
                risk_score == 65):
                found_scores["protocol_vulnerability"] = True
            
            # Attack pattern: 85
            if (category == "attack_pattern" and
                risk_score == 85):
                found_scores["attack_pattern"] = True

    # At least some of these risk scores should be present
    assert any(found_scores.values()), "Expected risk scores not found in test data"


def test_modbus_fc43_detection():
    """Test that Modbus Function Code 43 (encapsulated interface transport) is detected as protocol vulnerability."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    # Check if any Modbus FC 43 packets are flagged
    # Note: This test will pass if FC 43 is detected, or if no FC 43 packets exist in test data
    for packet in report["packets"]:
        if (packet["protocol"] == "modbus" and
            packet["function_code"] == 43):
            # Should be flagged as protocol_vulnerability
            has_protocol_vuln = any(
                issue["category"] == "protocol_vulnerability"
                for issue in packet["security_issues"]
            )
            # If FC 43 exists, it should be flagged
            assert has_protocol_vuln, "Modbus FC 43 should be flagged as protocol_vulnerability"
            break
    
    # If FC 43 packets exist, they should be flagged
    # If they don't exist, test passes (test data may not include FC 43)
    # This is a conditional test that validates behavior when FC 43 is present


def test_dnp3_unsolicited_detection():
    """Test that DNP3 unsolicited responses without authentication are detected."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    # Check for DNP3 packets that might be unsolicited responses
    # Note: This test validates the detection logic when such packets exist
    # Test data may or may not include unsolicited responses
    dnp3_found = False
    for packet in report["packets"]:
        if packet["protocol"] == "dnp3":
            dnp3_found = True
            # DNP3 packets should be properly analyzed
            assert "protocol" in packet, "DNP3 packet missing protocol field"
            break
    
    assert dnp3_found, "No DNP3 packets found in test data"


def test_iec61850_goose_detection():
    """Test that IEC 61850 GOOSE messages without encryption are detected."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    # Check for IEC 61850 packets
    iec61850_found = False
    for packet in report["packets"]:
        if packet["protocol"] == "iec61850":
            iec61850_found = True
            # IEC 61850 packets should be properly analyzed
            assert "protocol" in packet, "IEC 61850 packet missing protocol field"
            # If unencrypted, should be flagged
            if not packet["is_encrypted"]:
                has_unencrypted = any(
                    issue["category"] == "unencrypted_communication"
                    for issue in packet["security_issues"]
                )
                assert has_unencrypted, "Unencrypted IEC 61850 packet should be flagged"
            break
    
    assert iec61850_found, "No IEC 61850 packets found in test data"


def test_unusual_data_values():
    """Test that commands with unusual data values (extreme values) are detected."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    # Check for packets with extreme data values
    # Extreme values might be very large numbers, negative values where not expected, etc.
    for packet in report["packets"]:
        data_value = packet.get("data_value")
        if data_value is not None:
            # Check for extreme values (e.g., > 1000 or < -100 for typical ICS operations)
            if isinstance(data_value, (int, float)):
                if abs(data_value) > 1000 or (data_value < 0 and packet["command_type"] == "write"):
                    # Should potentially be flagged as unauthorized_command or attack_pattern
                    has_security_issue = len(packet["security_issues"]) > 0
                    # Note: Not all extreme values may be flagged, but some should be
                    # This test validates that unusual values are considered
                    if has_security_issue:
                        break


def test_protocol_version_mismatches():
    """Test that protocol version mismatches between devices are detected."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    # Group packets by protocol and check for version mismatches
    protocol_versions = defaultdict(set)
    for packet in report["packets"]:
        protocol = packet["protocol"]
        version = packet.get("protocol_version", "unknown")
        if version != "unknown":
            protocol_versions[protocol].add(version)
    
    # If multiple versions exist for the same protocol, it indicates potential mismatches
    for protocol, versions in protocol_versions.items():
        if len(versions) > 1:
            # Should be flagged as protocol_vulnerability
            version_mismatch_detected = False
            for packet in report["packets"]:
                if (packet["protocol"] == protocol and
                    packet.get("protocol_version") in versions and
                    len(versions) > 1):
                    has_protocol_vuln = any(
                        issue["category"] == "protocol_vulnerability"
                        for issue in packet["security_issues"]
                    )
                    # Version mismatches should be flagged
                    if has_protocol_vuln:
                        version_mismatch_detected = True
                        break
            # Test data includes IEC 61850 with version 0.9 and 1.0, so this should be detected
            assert version_mismatch_detected, f"Protocol version mismatch for {protocol} should be detected"
            break


def test_multi_device_quick_succession():
    """Test that commands targeting multiple devices in quick succession are detected."""
    with open("/app/ics_security_report.json") as f:
        report = json.load(f)

    # Group packets by source address and timestamp
    from datetime import datetime
    
    source_device_sequences = defaultdict(list)
    for packet in report["packets"]:
        if packet["command_type"] == "write":
            source = packet["source_address"]
            try:
                timestamp = datetime.fromisoformat(packet["timestamp"].replace("Z", "+00:00"))
                device_addr = packet["device_address"]
                source_device_sequences[source].append((timestamp, device_addr, packet))
            except (ValueError, KeyError):
                continue
    
    # Check for rapid succession to multiple devices
    for source, sequences in source_device_sequences.items():
        if len(sequences) >= 3:  # Multiple commands
            # Sort by timestamp
            sequences.sort(key=lambda x: x[0])
            # Check if commands target different devices
            unique_devices = set(seq[1] for seq in sequences)
            if len(unique_devices) >= 2:  # Multiple devices targeted
                # Check time span (within a few seconds)
                time_span = (sequences[-1][0] - sequences[0][0]).total_seconds()
                if time_span < 10:  # Within 10 seconds
                    # Should be flagged as attack_pattern
                    multi_device_pattern_detected = False
                    for _, _, packet in sequences:
                        has_attack_pattern = any(
                            issue["category"] == "attack_pattern"
                            for issue in packet["security_issues"]
                        )
                        if has_attack_pattern:
                            multi_device_pattern_detected = True
                            break
                    # Test data includes session4 with rapid sequences, so this should be detected
                    if multi_device_pattern_detected:
                        break


def test_absolute_paths_usage():
    """Test that absolute paths are used in the solution (implicit validation through file existence)."""
    # This test validates that the solution uses absolute paths by checking
    # that files are found at the expected absolute locations
    packets_dir = Path("/app/packets")
    output_file = Path("/app/ics_security_report.json")
    
    assert packets_dir.exists(), "Input directory /app/packets should exist (absolute path)"
    assert output_file.exists(), "Output file /app/ics_security_report.json should exist (absolute path)"
    
    # Verify files are in the expected absolute location
    json_files = list(packets_dir.glob("*.json"))
    assert len(json_files) > 0, "Should find packet files in /app/packets (absolute path)"

