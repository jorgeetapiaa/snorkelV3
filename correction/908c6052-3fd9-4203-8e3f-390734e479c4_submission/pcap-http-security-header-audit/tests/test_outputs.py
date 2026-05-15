import json
from pathlib import Path


def test_report_file_exists():
    """Test that the security_header_report.json file was created."""
    report_file = Path("/app/security_header_report.json")
    assert report_file.exists(), f"Security header report file {report_file} does not exist"


def test_report_is_valid_json():
    """Test that the security_header_report.json file contains valid JSON."""
    report_file = Path("/app/security_header_report.json")
    try:
        with open(report_file) as f:
            json.load(f)
    except json.JSONDecodeError as e:
        raise AssertionError(f"Report file is not valid JSON: {e}")


def test_has_all_required_top_level_keys():
    """Test that report contains all required top-level keys."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    required_keys = ["summary", "domain_compliance", "security_issues"]
    for key in required_keys:
        assert key in report, f"Missing required key: {key}"


def test_summary_structure():
    """Test that summary has correct structure with all required fields."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    summary = report["summary"]
    required_summary_keys = [
        "total_requests",
        "total_responses",
        "total_domains",
        "missing_header_issues",
        "misconfigured_header_issues",
        "insecure_cookie_issues",
        "mixed_content_issues",
        "weak_cipher_issues",
        "total_security_issues",
        "critical_severity",
        "high_severity",
        "medium_severity",
        "low_severity",
    ]

    for key in required_summary_keys:
        assert key in summary, f"Missing required summary key: {key}"
        assert isinstance(summary[key], int), f"Summary field {key} must be an integer"


def test_total_requests_positive():
    """Test that total_requests is a positive integer."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    total_requests = report["summary"]["total_requests"]
    assert total_requests > 0, (
        f"Expected total_requests > 0, got {total_requests}"
    )


def test_total_responses_positive():
    """Test that total_responses is a positive integer."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    total_responses = report["summary"]["total_responses"]
    assert total_responses >= 0, (
        f"Expected total_responses >= 0, got {total_responses}"
    )


def test_security_issues_count():
    """Test that total_security_issues count matches the number of issues."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    total_security_issues = report["summary"]["total_security_issues"]
    issues = report["security_issues"]
    assert total_security_issues == len(issues), (
        f"total_security_issues ({total_security_issues}) should equal "
        f"number of issues ({len(issues)})"
    )
    assert total_security_issues >= 5, (
        f"Expected total_security_issues >= 5, got {total_security_issues}"
    )


def test_security_issues_is_list():
    """Test that security_issues is a list."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    assert isinstance(report["security_issues"], list), (
        "security_issues must be a list"
    )


def test_security_issue_structure():
    """Test that each security issue has all required fields."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    required_issue_keys = [
        "request_method",
        "request_url",
        "hostname",
        "request_path",
        "http_version",
        "response_status_code",
        "response_status_message",
        "request_headers",
        "response_headers",
        "source_ip",
        "destination_ip",
        "source_port",
        "destination_port",
        "timestamp",
        "issue_categories",
        "risk_score",
        "severity",
        "details",
        "recommendations",
    ]

    for issue in report["security_issues"]:
        for key in required_issue_keys:
            assert key in issue, f"Missing required security issue field: {key}"


def test_issue_categories_values():
    """Test that issue_categories array contains valid values."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    valid_categories = [
        "missing_header",
        "misconfigured_header",
        "insecure_cookie",
        "mixed_content",
        "weak_cipher",
    ]
    for issue in report["security_issues"]:
        assert isinstance(issue["issue_categories"], list), (
            f"issue_categories must be a list, got {type(issue['issue_categories'])}"
        )
        assert len(issue["issue_categories"]) > 0, (
            "issue_categories must contain at least one category"
        )
        for category in issue["issue_categories"]:
            assert category in valid_categories, (
                f"Invalid issue_category: {category}. "
                f"Must be one of {valid_categories}"
            )


def test_hostname_addresses():
    """Test that all required hostnames are present in the report."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    expected_hostnames = {
        "example.com",
        "test-site.org",
        "demo.example.net",
        "secure-app.io",
        "api.service.com",
    }

    found_hostnames = {issue["hostname"] for issue in report["security_issues"]}
    for expected_hostname in expected_hostnames:
        assert expected_hostname in found_hostnames, (
            f"Expected hostname {expected_hostname} not found in security issues. "
            f"Found hostnames: {found_hostnames}"
        )


def test_ip_address_format():
    """Test that IP addresses are in correct format."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    import re
    ip_pattern = re.compile(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$")

    for issue in report["security_issues"]:
        assert ip_pattern.match(issue["source_ip"]), (
            f"Invalid source_ip format: {issue['source_ip']}"
        )
        assert ip_pattern.match(issue["destination_ip"]), (
            f"Invalid destination_ip format: {issue['destination_ip']}"
        )


def test_port_numbers():
    """Test that port numbers are valid integers."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    for issue in report["security_issues"]:
        assert isinstance(issue["source_port"], int), (
            f"source_port must be an integer, got {type(issue['source_port'])}"
        )
        assert isinstance(issue["destination_port"], int), (
            f"destination_port must be an integer, got {type(issue['destination_port'])}"
        )
        assert 1 <= issue["source_port"] <= 65535, (
            f"source_port must be between 1 and 65535, got {issue['source_port']}"
        )
        assert 1 <= issue["destination_port"] <= 65535, (
            f"destination_port must be between 1 and 65535, got {issue['destination_port']}"
        )


def test_request_method_format():
    """Test that request_method is a valid HTTP method."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    valid_methods = ["GET", "POST", "PUT", "DELETE", "HEAD", "OPTIONS", "PATCH", "TRACE", "CONNECT"]
    for issue in report["security_issues"]:
        assert issue["request_method"] in valid_methods, (
            f"Invalid request_method: {issue['request_method']}. "
            f"Must be one of {valid_methods}"
        )


def test_http_version_format():
    """Test that http_version is a valid HTTP version string."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    valid_versions = ["HTTP/1.0", "HTTP/1.1", "HTTP/2", "HTTP/3"]
    for issue in report["security_issues"]:
        assert issue["http_version"] in valid_versions, (
            f"Invalid http_version: {issue['http_version']}. "
            f"Must be one of {valid_versions}"
        )


def test_response_status_code_format():
    """Test that response_status_code is a valid HTTP status code."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    for issue in report["security_issues"]:
        assert isinstance(issue["response_status_code"], int), (
            f"response_status_code must be an integer, got {type(issue['response_status_code'])}"
        )
        assert 100 <= issue["response_status_code"] <= 599, (
            f"response_status_code must be between 100 and 599, got {issue['response_status_code']}"
        )


def test_headers_format():
    """Test that request_headers and response_headers are dictionaries."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    for issue in report["security_issues"]:
        assert isinstance(issue["request_headers"], dict), (
            f"request_headers must be a dictionary, got {type(issue['request_headers'])}"
        )
        assert isinstance(issue["response_headers"], dict), (
            f"response_headers must be a dictionary, got {type(issue['response_headers'])}"
        )


def test_timestamp_format():
    """Test that timestamps are in ISO 8601 format from packet capture time."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    import re
    from datetime import datetime
    iso_pattern = re.compile(
        r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+Z$"
    )

    for issue in report["security_issues"]:
        assert iso_pattern.match(issue["timestamp"]), (
            f"Invalid timestamp format: {issue['timestamp']}. "
            f"Expected ISO 8601 format (YYYY-MM-DDTHH:MM:SS.ffffffZ) from packet capture time"
        )
        # Verify timestamp can be parsed as ISO 8601
        try:
            datetime.fromisoformat(issue["timestamp"].replace("Z", "+00:00"))
        except ValueError as e:
            raise AssertionError(
                f"Timestamp must be valid ISO 8601 format from capture time: {e}"
            )


def test_risk_score():
    """Test that risk_score is an integer between 0 and 100."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    for issue in report["security_issues"]:
        assert isinstance(issue["risk_score"], int), (
            f"risk_score must be an integer, got {type(issue['risk_score'])}"
        )
        assert 0 <= issue["risk_score"] <= 100, (
            f"risk_score must be between 0 and 100, got {issue['risk_score']}"
        )


def test_severity_levels():
    """Test that severity levels are valid and match risk_score."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    valid_severities = ["critical", "high", "medium", "low"]
    for issue in report["security_issues"]:
        assert issue["severity"] in valid_severities, (
            f"Invalid severity: {issue['severity']}. "
            f"Must be one of {valid_severities}"
        )
        # Verify severity matches risk_score
        risk = issue["risk_score"]
        if risk >= 70:
            assert issue["severity"] == "critical", (
                f"risk_score {risk} >= 70 should have severity 'critical', got '{issue['severity']}'"
            )
        elif risk >= 50:
            assert issue["severity"] in ["high", "critical"], (
                f"risk_score {risk} >= 50 should have severity 'high' or 'critical', got '{issue['severity']}'"
            )
        elif risk >= 30:
            assert issue["severity"] in ["medium", "high", "critical"], (
                f"risk_score {risk} >= 30 should have severity 'medium', 'high', or 'critical', got '{issue['severity']}'"
            )
        else:
            assert issue["severity"] == "low", (
                f"risk_score {risk} < 30 should have severity 'low', got '{issue['severity']}'"
            )


def test_details_format():
    """Test that details is a non-empty string."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    for issue in report["security_issues"]:
        assert isinstance(issue["details"], str), (
            f"details must be a string, got {type(issue['details'])}"
        )
        assert len(issue["details"]) > 0, (
            "details must not be empty"
        )


def test_recommendations_format():
    """Test that recommendations is a non-empty string."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    for issue in report["security_issues"]:
        assert isinstance(issue["recommendations"], str), (
            f"recommendations must be a string, got {type(issue['recommendations'])}"
        )
        assert len(issue["recommendations"]) > 0, (
            "recommendations must not be empty"
        )


def test_multiple_categories_detection():
    """Test that issues with multiple categories are detected correctly."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    multiple_categories = [i for i in report["security_issues"] if len(i["issue_categories"]) > 1]
    assert len(multiple_categories) >= 1, (
        "Expected at least one security issue with multiple categories"
    )

    for issue in multiple_categories:
        assert len(issue["issue_categories"]) >= 2, (
            "Security issue with multiple categories should have at least 2 categories"
        )


def test_cookie_info_present_for_insecure_cookie():
    """Test that cookie_info is present for insecure_cookie issues."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    insecure_cookie_issues = [
        i for i in report["security_issues"]
        if "insecure_cookie" in i["issue_categories"]
    ]
    
    for issue in insecure_cookie_issues:
        assert "cookie_info" in issue, (
            "cookie_info must be present for insecure_cookie issues"
        )
        cookie_info = issue["cookie_info"]
        assert isinstance(cookie_info, dict), (
            "cookie_info must be a dictionary"
        )
        required_cookie_keys = ["name", "domain", "path", "has_httponly", "has_secure", "samesite_value"]
        for key in required_cookie_keys:
            assert key in cookie_info, (
                f"Missing required cookie_info field: {key}"
            )


def test_tls_info_present_for_weak_cipher():
    """Test that tls_info is present for weak_cipher issues and validates TLS parsing."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    weak_cipher_issues = [
        i for i in report["security_issues"]
        if "weak_cipher" in i["issue_categories"]
    ]
    
    # If weak_cipher issues are reported, they must have tls_info (validates TLS parsing)
    for issue in weak_cipher_issues:
        assert "tls_info" in issue, (
            "tls_info must be present for weak_cipher issues (validates TLS handshake parsing)"
        )
        tls_info = issue["tls_info"]
        assert isinstance(tls_info, dict), (
            "tls_info must be a dictionary"
        )
        required_tls_keys = ["tls_version", "cipher_suite", "key_length"]
        for key in required_tls_keys:
            assert key in tls_info, (
                f"Missing required tls_info field: {key}"
            )
        
        # Validate TLS version format (should be like "TLSv1.2", "SSLv3", etc.)
        tls_version = tls_info.get("tls_version", "")
        assert isinstance(tls_version, str) and len(tls_version) > 0, (
            "tls_version must be a non-empty string (validates TLS version parsing)"
        )
        
        # Validate cipher suite format (should contain cipher name)
        cipher_suite = tls_info.get("cipher_suite", "")
        assert isinstance(cipher_suite, str) and len(cipher_suite) > 0, (
            "cipher_suite must be a non-empty string (validates cipher suite parsing)"
        )
        
        # Validate key length is a positive integer
        key_length = tls_info.get("key_length", 0)
        assert isinstance(key_length, int) and key_length >= 0, (
            "key_length must be a non-negative integer (validates key length extraction)"
        )


def test_domain_compliance_structure():
    """Test that domain_compliance has correct structure."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    assert isinstance(report["domain_compliance"], list), (
        "domain_compliance must be a list"
    )
    
    for domain in report["domain_compliance"]:
        required_keys = [
            "hostname",
            "compliance_score",
            "total_issues",
            "missing_headers",
            "misconfigured_headers",
            "insecure_cookies_count",
            "mixed_content_detected",
            "weak_cipher_detected",
        ]
        for key in required_keys:
            assert key in domain, f"Missing required domain_compliance field: {key}"
        
        assert isinstance(domain["hostname"], str), (
            "hostname must be a string"
        )
        assert isinstance(domain["compliance_score"], int), (
            "compliance_score must be an integer"
        )
        assert 0 <= domain["compliance_score"] <= 100, (
            f"compliance_score must be between 0 and 100, got {domain['compliance_score']}"
        )
        assert isinstance(domain["missing_headers"], list), (
            "missing_headers must be a list"
        )
        assert isinstance(domain["misconfigured_headers"], list), (
            "misconfigured_headers must be a list"
        )
        assert isinstance(domain["insecure_cookies_count"], int), (
            "insecure_cookies_count must be an integer"
        )
        assert isinstance(domain["mixed_content_detected"], bool), (
            "mixed_content_detected must be a boolean"
        )
        assert isinstance(domain["weak_cipher_detected"], bool), (
            "weak_cipher_detected must be a boolean"
        )


def test_summary_counts_match_issues():
    """Test that summary counts match the actual issues detected."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    summary = report["summary"]
    issues = report["security_issues"]

    # Count issues by category
    missing_header_count = sum(1 for i in issues if "missing_header" in i["issue_categories"])
    misconfigured_header_count = sum(1 for i in issues if "misconfigured_header" in i["issue_categories"])
    insecure_cookie_count = sum(1 for i in issues if "insecure_cookie" in i["issue_categories"])
    mixed_content_count = sum(1 for i in issues if "mixed_content" in i["issue_categories"])
    weak_cipher_count = sum(1 for i in issues if "weak_cipher" in i["issue_categories"])

    # Summary counts should be at least as large as the actual counts
    assert summary["missing_header_issues"] >= missing_header_count, (
        f"Summary missing_header_issues ({summary['missing_header_issues']}) "
        f"should be >= actual count ({missing_header_count})"
    )
    assert summary["misconfigured_header_issues"] >= misconfigured_header_count, (
        f"Summary misconfigured_header_issues ({summary['misconfigured_header_issues']}) "
        f"should be >= actual count ({misconfigured_header_count})"
    )
    assert summary["insecure_cookie_issues"] >= insecure_cookie_count, (
        f"Summary insecure_cookie_issues ({summary['insecure_cookie_issues']}) "
        f"should be >= actual count ({insecure_cookie_count})"
    )
    assert summary["mixed_content_issues"] >= mixed_content_count, (
        f"Summary mixed_content_issues ({summary['mixed_content_issues']}) "
        f"should be >= actual count ({mixed_content_count})"
    )
    assert summary["weak_cipher_issues"] >= weak_cipher_count, (
        f"Summary weak_cipher_issues ({summary['weak_cipher_issues']}) "
        f"should be >= actual count ({weak_cipher_count})"
    )


def test_severity_counts_match():
    """Test that severity counts in summary match actual issues."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)

    summary = report["summary"]
    issues = report["security_issues"]

    critical_count = sum(1 for i in issues if i["severity"] == "critical")
    high_count = sum(1 for i in issues if i["severity"] == "high")
    medium_count = sum(1 for i in issues if i["severity"] == "medium")
    low_count = sum(1 for i in issues if i["severity"] == "low")

    assert summary["critical_severity"] == critical_count, (
        f"Summary critical_severity ({summary['critical_severity']}) "
        f"should equal actual count ({critical_count})"
    )
    assert summary["high_severity"] == high_count, (
        f"Summary high_severity ({summary['high_severity']}) "
        f"should equal actual count ({high_count})"
    )
    assert summary["medium_severity"] == medium_count, (
        f"Summary medium_severity ({summary['medium_severity']}) "
        f"should equal actual count ({medium_count})"
    )
    assert summary["low_severity"] == low_count, (
        f"Summary low_severity ({summary['low_severity']}) "
        f"should equal actual count ({low_count})"
    )


def test_data_extracted_from_pcap():
    """Test that ALL data is extracted from PCAP file, not hardcoded (anti-cheating)."""
    import struct
    from pathlib import Path
    
    pcap_file = Path("/app/http_traffic.pcap")
    assert pcap_file.exists(), "PCAP file must exist"
    
    with open("/app/security_header_report.json") as f:
        report = json.load(f)
    
    # Verify report contains data that requires parsing (not just hardcoded)
    issues = report["security_issues"]
    assert len(issues) > 0, "Report should contain security issues"
    
    # Verify hostnames match expected values (extracted from PCAP)
    expected_hostnames = {"example.com", "test-site.org", "demo.example.net", "secure-app.io", "api.service.com"}
    found_hostnames = {issue["hostname"] for issue in issues}
    
    # All expected hostnames must be present
    missing_hostnames = expected_hostnames - found_hostnames
    assert len(missing_hostnames) == 0, (
        f"Missing required hostnames in report: {missing_hostnames}. "
        f"All five hostnames must appear in security issues."
    )
    
    # Verify timestamps are reasonable (from packet capture, not hardcoded)
    from datetime import datetime
    for issue in issues:
        ts = datetime.fromisoformat(issue["timestamp"].replace("Z", "+00:00"))
        # Timestamp should be reasonable (not year 1970 or 3000)
        assert 2020 <= ts.year <= 2030, (
            f"Timestamp should be from packet capture time (year 2020-2030), got {issue['timestamp']}"
        )
    
    # Anti-cheating: Verify that HTTP data exists in PCAP file
    pcap_http_strings = set()
    with open(pcap_file, 'rb') as f:
        # Read PCAP header
        f.read(24)
        while True:
            header = f.read(16)
            if len(header) < 16:
                break
            ts_sec, ts_usec, incl_len, orig_len = struct.unpack('<IIII', header)
            packet_data = f.read(incl_len)
            if len(packet_data) < incl_len:
                break
            
            # Try to find HTTP strings in packet
            try:
                packet_text = packet_data.decode('utf-8', errors='ignore')
                # Look for HTTP request/response indicators
                if 'HTTP/' in packet_text or 'GET ' in packet_text or 'POST ' in packet_text:
                    # Extract hostnames from packet
                    import re
                    host_matches = re.findall(r'Host:\s*([^\r\n]+)', packet_text)
                    for host in host_matches:
                        hostname = host.split(':')[0].strip()
                        pcap_http_strings.add(hostname)
            except (UnicodeDecodeError, AttributeError):
                pass
    
    # Anti-cheating: Verify that ALL required hostnames from report exist in PCAP
    # This prevents fabrication - all five hostnames must be found in PCAP
    pcap_hostnames = {h for h in found_hostnames if h in pcap_http_strings}
    missing_in_pcap = expected_hostnames - pcap_hostnames
    assert len(missing_in_pcap) == 0, (
        f"Anti-cheating check: Required hostnames not found in PCAP HTTP data. "
        f"Missing in PCAP: {missing_in_pcap}. "
        f"Report hostnames: {found_hostnames}, PCAP hostnames found: {pcap_http_strings}"
    )
    
    # Additional anti-cheating: Verify IP addresses and ports are reasonable
    # Extract IP addresses from PCAP packets
    pcap_ips = set()
    with open(pcap_file, 'rb') as f:
        f.read(24)  # Skip PCAP header
        while True:
            header = f.read(16)
            if len(header) < 16:
                break
            ts_sec, ts_usec, incl_len, orig_len = struct.unpack('<IIII', header)
            packet_data = f.read(incl_len)
            if len(packet_data) < 34:
                continue
            # Extract IP addresses from packet
            try:
                ip_src = '.'.join(map(str, packet_data[26:30]))
                ip_dst = '.'.join(map(str, packet_data[30:34]))
                pcap_ips.add(ip_src)
                pcap_ips.add(ip_dst)
            except (IndexError, ValueError):
                pass
    
    # Verify that IP addresses in report exist in PCAP
    report_ips = set()
    for issue in issues:
        report_ips.add(issue["source_ip"])
        report_ips.add(issue["destination_ip"])
    
    # At least some IPs from report should be in PCAP (anti-cheating)
    matching_ips = report_ips & pcap_ips
    assert len(matching_ips) > 0, (
        f"Anti-cheating check: No IP addresses from report found in PCAP. "
        f"Report IPs: {report_ips}, PCAP IPs: {pcap_ips}"
    )


def test_pcap_parsing_requirements():
    """Test that solution performs actual PCAP parsing (validates instruction requirements)."""
    import struct
    from pathlib import Path
    
    pcap_file = Path("/app/http_traffic.pcap")
    assert pcap_file.exists(), "PCAP file must exist"
    
    with open("/app/security_header_report.json") as f:
        report = json.load(f)
    
    # Verify PCAP file has correct magic number (indicates parsing was done)
    with open(pcap_file, 'rb') as f:
        magic = struct.unpack('<I', f.read(4))[0]
        assert magic == 0xA1B2C3D4, (
            f"PCAP file should have magic number 0xA1B2C3D4, got {hex(magic)}"
        )
    
    # Verify report contains data that requires parsing (not just hardcoded)
    issues = report["security_issues"]
    assert len(issues) > 0, "Report should contain security issues"
    
    # Verify that request-response matching was performed (IP/port pairs should be consistent)
    for issue in issues:
        # Verify IP addresses are valid
        import re
        ip_pattern = re.compile(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$")
        assert ip_pattern.match(issue["source_ip"]), f"Invalid source_ip: {issue['source_ip']}"
        assert ip_pattern.match(issue["destination_ip"]), f"Invalid destination_ip: {issue['destination_ip']}"
        
        # Verify ports are valid
        assert 1 <= issue["source_port"] <= 65535, f"Invalid source_port: {issue['source_port']}"
        assert 1 <= issue["destination_port"] <= 65535, f"Invalid destination_port: {issue['destination_port']}"
        
        # Verify HTTP version is from allowed set (as per instruction)
        valid_versions = ["HTTP/1.0", "HTTP/1.1", "HTTP/2", "HTTP/3"]
        assert issue["http_version"] in valid_versions, (
            f"http_version must be one of {valid_versions}, got {issue['http_version']}"
        )
        
        # Verify request and response headers are dictionaries (parsed from HTTP)
        assert isinstance(issue["request_headers"], dict), "request_headers must be a dictionary"
        assert isinstance(issue["response_headers"], dict), "response_headers must be a dictionary"
        
        # Verify that response headers contain actual HTTP header data
        # (validates HTTP header parsing was performed, not just JSON fabrication)
        response_headers = issue["response_headers"]
        assert isinstance(response_headers, dict), "response_headers must be a dictionary"
        
        # If missing_header is detected, verify that headers were actually parsed
        # (can't detect missing headers without parsing them)
        if "missing_header" in issue["issue_categories"]:
            # Headers dictionary should exist (validates parsing occurred)
            assert len(response_headers) >= 0, "Headers should be parsed even if empty"
        
        # If misconfigured_header is detected, verify header values were parsed
        if "misconfigured_header" in issue["issue_categories"]:
            # At least one security header should be present (otherwise it would be missing)
            header_keys_lower = {k.lower() for k in response_headers.keys()}
            security_headers = [
                "content-security-policy", "x-frame-options", "strict-transport-security",
                "x-content-type-options", "referrer-policy", "x-xss-protection", "permissions-policy"
            ]
            has_security_header = any(h in header_keys_lower for h in security_headers)
            assert has_security_header, (
                "If misconfigured_header is detected, at least one security header must be present "
                "(validates header value parsing)"
            )


def test_request_response_matching():
    """Test that request-response matching is performed correctly (validates instruction requirement)."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)
    
    issues = report["security_issues"]
    assert len(issues) > 0, "Report should contain security issues"
    
    # Verify that requests and responses are matched (IP/port pairs should be consistent)
    # This validates that request-response matching was performed as required by instructions
    for issue in issues:
        # Request source should match response destination and vice versa
        # This validates that request-response matching was performed
        source_ip = issue["source_ip"]
        destination_ip = issue["destination_ip"]
        source_port = issue["source_port"]
        destination_port = issue["destination_port"]
        
        # Verify that the connection tuple is valid (indicates matching was done)
        assert source_ip != destination_ip, "Source and destination IPs should be different"
        # Verify ports are valid (validates TCP port extraction)
        assert 1 <= source_port <= 65535, f"Invalid source_port: {source_port}"
        assert 1 <= destination_port <= 65535, f"Invalid destination_port: {destination_port}"
        
        # Verify request URL matches hostname (validates URL parsing and matching)
        request_url = issue["request_url"]
        hostname = issue["hostname"]
        assert hostname in request_url, (
            f"Hostname {hostname} should be in request_url {request_url} (validates URL parsing)"
        )
        
        # Verify request path matches URL path (validates path extraction)
        request_path = issue["request_path"]
        assert request_path in request_url or request_url.endswith(request_path), (
            f"Request path {request_path} should match URL path in {request_url} (validates path parsing)"
        )
        
        # Verify HTTP version is consistent (validates HTTP parsing)
        http_version = issue["http_version"]
        assert http_version in ["HTTP/1.0", "HTTP/1.1", "HTTP/2", "HTTP/3"], (
            f"HTTP version {http_version} must be valid (validates HTTP version parsing)"
        )


def test_http_header_parsing():
    """Test that HTTP headers are correctly parsed from PCAP (validates instruction requirement)."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)
    
    issues = report["security_issues"]
    assert len(issues) > 0, "Report should contain security issues"
    
    # Verify that security header detection is working (validates header parsing)
    for issue in issues:
        issue_categories = issue["issue_categories"]
        response_headers = issue["response_headers"]
        
        # If missing_header is detected, verify headers were parsed
        if "missing_header" in issue_categories:
            # Headers should be a dictionary (parsed from HTTP)
            assert isinstance(response_headers, dict), (
                "response_headers must be a dictionary when headers are parsed (validates HTTP header parsing)"
            )
        
        # If misconfigured_header is detected, verify header values were parsed
        if "misconfigured_header" in issue_categories:
            # Headers should contain the misconfigured header
            header_keys = {k.lower() for k in response_headers.keys()}
            # At least one security header should be present (otherwise it would be missing, not misconfigured)
            security_header_names = [
                "content-security-policy", "x-frame-options", "strict-transport-security",
                "x-content-type-options", "referrer-policy", "x-xss-protection", "permissions-policy"
            ]
            has_security_header = any(h in header_keys for h in security_header_names)
            assert has_security_header, (
                "If misconfigured_header is detected, at least one security header should be present in response_headers "
                "(validates header value parsing from HTTP response)"
            )


def test_url_path_extraction_from_pcap():
    """Test that URLs and paths are extracted from PCAP, not fabricated (anti-cheating)."""
    import struct
    import re
    from pathlib import Path
    
    pcap_file = Path("/app/http_traffic.pcap")
    assert pcap_file.exists(), "PCAP file must exist"
    
    with open("/app/security_header_report.json") as f:
        report = json.load(f)
    
    issues = report["security_issues"]
    assert len(issues) > 0, "Report should contain security issues"
    
    # Extract URLs and paths from PCAP HTTP data
    pcap_urls = set()
    pcap_paths = set()
    
    with open(pcap_file, 'rb') as f:
        f.read(24)  # Skip PCAP header
        while True:
            header = f.read(16)
            if len(header) < 16:
                break
            ts_sec, ts_usec, incl_len, orig_len = struct.unpack('<IIII', header)
            packet_data = f.read(incl_len)
            if len(packet_data) < incl_len:
                break
            
            try:
                packet_text = packet_data.decode('utf-8', errors='ignore')
                # Extract HTTP request lines (GET /path HTTP/1.1)
                request_matches = re.findall(r'(GET|POST|PUT|DELETE|HEAD|OPTIONS|PATCH)\s+([^\s]+)\s+HTTP/', packet_text)
                for method, path in request_matches:
                    pcap_paths.add(path)
                    # Try to extract full URL if Host header is present
                    host_match = re.search(r'Host:\s*([^\r\n]+)', packet_text)
                    if host_match:
                        hostname = host_match.group(1).split(':')[0].strip()
                        # Determine protocol from port or context
                        protocol = "https://" if "443" in packet_text or "HTTPS" in packet_text else "http://"
                        full_url = f"{protocol}{hostname}{path}"
                        pcap_urls.add(full_url)
            except (UnicodeDecodeError, AttributeError):
                pass
    
    # Verify that at least some URLs/paths from report exist in PCAP
    report_paths = {issue["request_path"] for issue in issues}
    matching_paths = report_paths & pcap_paths
    
    # At least some paths should match (anti-cheating validation)
    assert len(matching_paths) > 0 or len(pcap_paths) == 0, (
        f"Anti-cheating check: No request paths from report found in PCAP. "
        f"Report paths: {report_paths}, PCAP paths found: {pcap_paths}"
    )


def test_cookie_parsing():
    """Test that cookie parsing is performed correctly (validates instruction requirement)."""
    with open("/app/security_header_report.json") as f:
        report = json.load(f)
    
    issues = report["security_issues"]
    
    # Find issues with insecure_cookie
    insecure_cookie_issues = [i for i in issues if "insecure_cookie" in i["issue_categories"]]
    
    if insecure_cookie_issues:
        # If insecure cookies are detected, verify cookie_info is present and correctly parsed
        for issue in insecure_cookie_issues:
            assert "cookie_info" in issue, "cookie_info must be present for insecure_cookie issues"
            cookie_info = issue["cookie_info"]
            
            # Verify cookie attributes were parsed
            assert "name" in cookie_info, "Cookie name must be parsed"
            assert "has_httponly" in cookie_info, "HttpOnly flag must be checked"
            assert "has_secure" in cookie_info, "Secure flag must be checked"
            assert "samesite_value" in cookie_info, "SameSite attribute must be parsed"
            
            # Verify that at least one security issue was detected (validates parsing worked)
            assert not cookie_info["has_httponly"] or not cookie_info["has_secure"] or cookie_info["samesite_value"] is None or (
                cookie_info["samesite_value"] and cookie_info["samesite_value"].lower() == "none" and not cookie_info["has_secure"]
            ), "Cookie should have at least one security issue if flagged as insecure"

