#!/usr/bin/env python3
"""
ICS Protocol Security Analyzer
Analyzes ICS protocol packets (Modbus, DNP3, IEC 61850) to detect security vulnerabilities.
"""

import json
from pathlib import Path
from collections import defaultdict


def calculate_risk_score(issue_type, packet):
    """Calculate risk score based on issue type and packet characteristics."""
    if issue_type == "unencrypted_communication":
        if packet["command_type"] == "write" and packet.get("register_address") and 40001 <= packet.get("register_address", 0) <= 40010:
            return 90  # Critical: unencrypted write to critical register
        return 70  # High: unencrypted communication
    
    elif issue_type == "missing_authentication":
        if packet["command_type"] == "write":
            return 85  # Critical: write without authentication
        return 40  # Medium: read without authentication
    
    elif issue_type == "weak_access_control":
        if packet["command_type"] == "write":
            if packet.get("access_level") == "guest":
                return 80  # Critical: guest performing writes
            elif packet.get("access_level") == "operator":
                return 75  # High: operator performing writes
            elif packet.get("access_level") is None:
                return 85  # Critical: missing access level on write
        return 50  # Medium: weak access on read
    
    elif issue_type == "unauthorized_command":
        return 80  # Critical: unauthorized command to critical register
    
    elif issue_type == "protocol_vulnerability":
        return 65  # High: protocol vulnerability
    
    elif issue_type == "attack_pattern":
        return 85  # Critical: attack pattern detected
    
    return 50  # Default medium risk


def get_severity(risk_score):
    """Get severity level from risk score."""
    if risk_score >= 80:
        return "critical"
    elif risk_score >= 60:
        return "high"
    elif risk_score >= 40:
        return "medium"
    else:
        return "low"


def detect_security_issues(packet, all_packets_by_source):
    """Detect security issues in a packet."""
    issues = []
    
    # 1. Unencrypted communication
    if not packet["is_encrypted"]:
        risk_score = calculate_risk_score("unencrypted_communication", packet)
        issues.append({
            "category": "unencrypted_communication",
            "description": f"Packet is not encrypted, exposing {packet['protocol']} protocol data in plaintext",
            "risk_score": risk_score,
            "severity": get_severity(risk_score),
            "affected_fields": ["is_encrypted"]
        })
    
    # 2. Missing authentication
    if packet["command_type"] == "write" and not packet["has_authentication"]:
        risk_score = calculate_risk_score("missing_authentication", packet)
        issues.append({
            "category": "missing_authentication",
            "description": f"Write command (function code {packet['function_code']}) lacks authentication",
            "risk_score": risk_score,
            "severity": get_severity(risk_score),
            "affected_fields": ["has_authentication", "command_type"]
        })
    
    # 3. Weak access control
    if packet["command_type"] == "write":
        access_level = packet.get("access_level")
        if access_level in ["operator", "guest"]:
            risk_score = calculate_risk_score("weak_access_control", packet)
            issues.append({
                "category": "weak_access_control",
                "description": f"Write command performed with {access_level} access level, insufficient for control operations",
                "risk_score": risk_score,
                "severity": get_severity(risk_score),
                "affected_fields": ["access_level", "command_type"]
            })
        elif access_level is None:
            risk_score = calculate_risk_score("weak_access_control", packet)
            issues.append({
                "category": "weak_access_control",
                "description": "Write command has missing access level, indicating weak access control",
                "risk_score": risk_score,
                "severity": get_severity(risk_score),
                "affected_fields": ["access_level", "command_type"]
            })
    
    # 4. Unauthorized command (critical registers, unusual data values)
    if (packet["protocol"] == "modbus" and 
        packet.get("register_address") is not None and
        40001 <= packet["register_address"] <= 40010 and
        packet["command_type"] == "write"):
        risk_score = calculate_risk_score("unauthorized_command", packet)
        issues.append({
            "category": "unauthorized_command",
            "description": f"Write command to critical register {packet['register_address']} (40001-40010 range)",
            "risk_score": risk_score,
            "severity": get_severity(risk_score),
            "affected_fields": ["register_address", "command_type"]
        })
    
    # Check for unusual data values (extreme values, negative where not expected)
    data_value = packet.get("data_value")
    if (data_value is not None and 
        packet["command_type"] == "write" and
        isinstance(data_value, (int, float))):
        # Extreme positive values (> 1000) or negative values for writes
        if abs(data_value) > 1000 or (data_value < 0):
            # Check if not already flagged
            has_unauthorized = any(issue["category"] == "unauthorized_command" for issue in issues)
            if not has_unauthorized:
                risk_score = calculate_risk_score("unauthorized_command", packet)
                issues.append({
                    "category": "unauthorized_command",
                    "description": f"Write command with unusual data value {data_value} (extreme or negative)",
                    "risk_score": risk_score,
                    "severity": get_severity(risk_score),
                    "affected_fields": ["data_value", "command_type"]
                })
    
    # 5. Protocol vulnerability (outdated versions, Modbus FC 43, DNP3 unsolicited, IEC 61850 GOOSE)
    protocol_version = packet.get("protocol_version", "unknown")
    if protocol_version != "unknown":
        try:
            version_float = float(protocol_version)
            # Check for outdated versions
            if packet["protocol"] == "iec61850" and version_float < 1.0:
                risk_score = calculate_risk_score("protocol_vulnerability", packet)
                issues.append({
                    "category": "protocol_vulnerability",
                    "description": f"Outdated protocol version {protocol_version} with known vulnerabilities",
                    "risk_score": risk_score,
                    "severity": get_severity(risk_score),
                    "affected_fields": ["protocol_version"]
                })
        except (ValueError, TypeError):
            pass
    
    # Modbus Function Code 43 (encapsulated interface transport) - potential vulnerability
    if (packet["protocol"] == "modbus" and
        packet["function_code"] == 43):
        risk_score = calculate_risk_score("protocol_vulnerability", packet)
        issues.append({
            "category": "protocol_vulnerability",
            "description": "Modbus Function Code 43 (encapsulated interface transport) without proper validation",
            "risk_score": risk_score,
            "severity": get_severity(risk_score),
            "affected_fields": ["function_code"]
        })
    
    # DNP3 unsolicited responses without authentication
    if (packet["protocol"] == "dnp3" and
        packet["command_type"] in ["read", "response"] and
        not packet["has_authentication"]):
        # Check if this might be an unsolicited response (heuristic: response without prior request)
        risk_score = calculate_risk_score("protocol_vulnerability", packet)
        issues.append({
            "category": "protocol_vulnerability",
            "description": "DNP3 unsolicited response without authentication",
            "risk_score": risk_score,
            "severity": get_severity(risk_score),
            "affected_fields": ["has_authentication", "command_type"]
        })
    
    # IEC 61850 GOOSE messages without encryption
    if (packet["protocol"] == "iec61850" and
        not packet["is_encrypted"]):
        # GOOSE messages should be encrypted
        has_unencrypted = any(issue["category"] == "unencrypted_communication" for issue in issues)
        if not has_unencrypted:
            risk_score = calculate_risk_score("unencrypted_communication", packet)
            issues.append({
                "category": "unencrypted_communication",
                "description": "IEC 61850 GOOSE message without encryption",
                "risk_score": risk_score,
                "severity": get_severity(risk_score),
                "affected_fields": ["is_encrypted"]
            })
    
    # 6. Attack pattern (rapid write sequences and unexpected source addresses)
    source = packet["source_address"]
    source_packets = all_packets_by_source.get(source, [])
    write_packets = [p for p in source_packets if p.get("command_type") == "write"]
    if len(write_packets) >= 5:  # Rapid sequence threshold
        risk_score = calculate_risk_score("attack_pattern", packet)
        issues.append({
            "category": "attack_pattern",
            "description": f"Rapid sequence of {len(write_packets)} write commands from {source}, potential flooding or attack pattern",
            "risk_score": risk_score,
            "severity": get_severity(risk_score),
            "affected_fields": ["source_address", "command_type"]
        })
    
    # 7. Unexpected source address (potential attack pattern)
    # Expected ICS controller addresses are typically in 192.168.x.x range
    expected_subnets = ["192.168."]
    is_unexpected_source = not any(source.startswith(subnet) for subnet in expected_subnets)
    if is_unexpected_source and packet["command_type"] == "write":
        # Check if not already flagged as attack_pattern
        has_attack_pattern = any(issue["category"] == "attack_pattern" for issue in issues)
        if not has_attack_pattern:
            risk_score = calculate_risk_score("attack_pattern", packet)
            issues.append({
                "category": "attack_pattern",
                "description": f"Write command from unexpected source address {source}, potential unauthorized access or attack",
                "risk_score": risk_score,
                "severity": get_severity(risk_score),
                "affected_fields": ["source_address", "command_type"]
            })
    
    return issues


def analyze_packets():
    """Main analysis function."""
    packets_dir = Path("/app/packets")
    output_file = Path("/app/ics_security_report.json")
    
    all_packets = []
    packet_files_processed = 0
    
    # First pass: collect all packets and group by source
    all_packets_by_source = defaultdict(list)
    
    for json_file in sorted(packets_dir.glob("*.json")):
        try:
            with open(json_file) as f:
                data = json.load(f)
                if "packets" in data and isinstance(data["packets"], list):
                    packet_files_processed += 1
                    filename = json_file.name
                    protocol = data.get("protocol", "unknown")
                    
                    for packet_data in data["packets"]:
                        # Normalize packet structure
                        packet = {
                            "packet_file": filename,
                            "protocol": protocol,
                            "timestamp": packet_data.get("timestamp", ""),
                            "source_address": packet_data.get("source_address", ""),
                            "destination_address": packet_data.get("destination_address", ""),
                            "source_port": packet_data.get("source_port", 0),
                            "destination_port": packet_data.get("destination_port", 0),
                            "protocol_version": str(packet_data.get("protocol_version", "unknown")),
                            "function_code": packet_data.get("function_code", 0),
                            "device_address": packet_data.get("device_address", 0),
                            "register_address": packet_data.get("register_address"),
                            "data_value": packet_data.get("data_value"),
                            "command_type": packet_data.get("command_type", "read"),
                            "is_encrypted": packet_data.get("is_encrypted", False),
                            "has_authentication": packet_data.get("has_authentication", False),
                            "access_level": packet_data.get("access_level"),
                            "security_issues": []
                        }
                        all_packets.append(packet)
                        all_packets_by_source[packet["source_address"]].append(packet)
        except (json.JSONDecodeError, KeyError) as e:
            print(f"Error processing {json_file}: {e}")
            continue
    
    # Second pass: detect security issues
    for packet in all_packets:
        packet["security_issues"] = detect_security_issues(packet, all_packets_by_source)
    
    # Calculate summary statistics
    total_packets = len(all_packets)
    total_issues = sum(len(p["security_issues"]) for p in all_packets)
    
    critical_issues = sum(
        len([i for i in p["security_issues"] if i["severity"] == "critical"])
        for p in all_packets
    )
    high_issues = sum(
        len([i for i in p["security_issues"] if i["severity"] == "high"])
        for p in all_packets
    )
    medium_issues = sum(
        len([i for i in p["security_issues"] if i["severity"] == "medium"])
        for p in all_packets
    )
    low_issues = sum(
        len([i for i in p["security_issues"] if i["severity"] == "low"])
        for p in all_packets
    )
    
    # Protocol counts
    protocols_analyzed = defaultdict(int)
    for packet in all_packets:
        protocols_analyzed[packet["protocol"]] += 1
    
    # Issue category counts
    issue_categories = defaultdict(int)
    for packet in all_packets:
        for issue in packet["security_issues"]:
            issue_categories[issue["category"]] += 1
    
    # Exposed devices
    device_vulns = defaultdict(lambda: {"total": 0, "critical": 0})
    for packet in all_packets:
        if len(packet["security_issues"]) > 0:
            device_key = (packet["device_address"], packet["protocol"])
            device_vulns[device_key]["total"] += len(packet["security_issues"])
            device_vulns[device_key]["critical"] += len(
                [i for i in packet["security_issues"] if i["severity"] == "critical"]
            )
    
    exposed_devices = [
        {
            "device_address": device_addr,
            "protocol": protocol,
            "vulnerability_count": counts["total"],
            "critical_vulnerabilities": counts["critical"]
        }
        for (device_addr, protocol), counts in device_vulns.items()
    ]
    
    # Generate recommendations
    recommendations = [
        "Implement encryption (TLS/SSL) for all ICS protocol communications to protect against eavesdropping and man-in-the-middle attacks",
        "Require strong authentication for all write and control commands, especially those targeting critical registers and devices",
        "Enforce proper access control with role-based permissions, ensuring only authorized personnel can perform control operations",
        "Monitor and alert on rapid command sequences and unusual access patterns that may indicate attack attempts",
        "Keep ICS protocol implementations up-to-date with latest security patches and avoid using deprecated protocol versions",
        "Implement network segmentation to isolate critical ICS devices and restrict access from unauthorized network segments"
    ]
    
    # Build report
    report = {
        "analysis_summary": {
            "total_packet_files": packet_files_processed,
            "total_packets": total_packets,
            "total_issues": total_issues,
            "critical_issues": critical_issues,
            "high_issues": high_issues,
            "medium_issues": medium_issues,
            "low_issues": low_issues,
            "protocols_analyzed": {
                "modbus": protocols_analyzed.get("modbus", 0),
                "dnp3": protocols_analyzed.get("dnp3", 0),
                "iec61850": protocols_analyzed.get("iec61850", 0)
            },
            "issue_categories": {
                "unencrypted_communication": issue_categories.get("unencrypted_communication", 0),
                "missing_authentication": issue_categories.get("missing_authentication", 0),
                "weak_access_control": issue_categories.get("weak_access_control", 0),
                "unauthorized_command": issue_categories.get("unauthorized_command", 0),
                "protocol_vulnerability": issue_categories.get("protocol_vulnerability", 0),
                "attack_pattern": issue_categories.get("attack_pattern", 0)
            },
            "exposed_devices": exposed_devices
        },
        "packets": all_packets,
        "recommendations": recommendations
    }
    
    # Write report
    with open(output_file, "w") as f:
        json.dump(report, f, indent=2)
    
    print(f"Analysis complete: {total_packets} packets analyzed, {total_issues} security issues found")


if __name__ == "__main__":
    analyze_packets()

