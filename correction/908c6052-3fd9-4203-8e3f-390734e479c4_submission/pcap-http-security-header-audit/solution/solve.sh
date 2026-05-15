#!/bin/bash

cat << 'EOF' > /app/analyze_http_security.py
#!/usr/bin/env python3
"""Analyze PCAP file for HTTP/HTTPS security header issues by parsing PCAP format directly."""

import json
import struct
import re
from datetime import datetime
from collections import defaultdict
from urllib.parse import urlparse

def parse_cookie(cookie_header):
    """Parse Set-Cookie header to extract cookie attributes."""
    cookie_info = {
        "name": "",
        "domain": "",
        "path": "/",
        "has_httponly": False,
        "has_secure": False,
        "samesite_value": None
    }
    
    # Split cookie value from attributes
    parts = cookie_header.split(';')
    if parts:
        name_value = parts[0].strip()
        if '=' in name_value:
            cookie_info["name"] = name_value.split('=', 1)[0].strip()
    
    # Parse attributes
    for part in parts[1:]:
        part = part.strip().lower()
        if part == "httponly":
            cookie_info["has_httponly"] = True
        elif part == "secure":
            cookie_info["has_secure"] = True
        elif part.startswith("domain="):
            cookie_info["domain"] = part.split("=", 1)[1].strip()
        elif part.startswith("path="):
            cookie_info["path"] = part.split("=", 1)[1].strip()
        elif part.startswith("samesite="):
            samesite = part.split("=", 1)[1].strip().lower()
            cookie_info["samesite_value"] = samesite.capitalize() if samesite else None
    
    return cookie_info

def parse_http_headers(http_data):
    """Parse HTTP headers from HTTP message data."""
    headers = {}
    lines = http_data.split('\r\n')
    
    for line in lines[1:]:  # Skip request/response line
        if not line:
            break
        if ':' in line:
            key, value = line.split(':', 1)
            key = key.strip().lower()
            value = value.strip()
            if key in headers:
                # Handle multiple headers with same name
                if isinstance(headers[key], list):
                    headers[key].append(value)
                else:
                    headers[key] = [headers[key], value]
            else:
                headers[key] = value
    
    return headers

def check_missing_headers(response_headers):
    """Check for missing security headers."""
    required_headers = [
        "content-security-policy",
        "x-frame-options",
        "strict-transport-security",
        "x-content-type-options",
        "referrer-policy",
        "x-xss-protection",
        "permissions-policy"
    ]
    
    missing = []
    header_keys = {k.lower(): v for k, v in response_headers.items()}
    
    for header in required_headers:
        if header not in header_keys:
            missing.append(header)
    
    return missing

def check_misconfigured_headers(response_headers):
    """Check for misconfigured security headers."""
    misconfigured = []
    header_keys = {k.lower(): v for k, v in response_headers.items()}
    
    # Check Content-Security-Policy
    if "content-security-policy" in header_keys:
        csp = header_keys["content-security-policy"].lower()
        if not csp or csp.strip() == "":
            misconfigured.append("Content-Security-Policy")
        elif "unsafe-inline" in csp or "unsafe-eval" in csp or "*" in csp:
            misconfigured.append("Content-Security-Policy")
    
    # Check X-Frame-Options
    if "x-frame-options" in header_keys:
        xfo = header_keys["x-frame-options"].lower()
        if not xfo or xfo.strip() == "":
            misconfigured.append("X-Frame-Options")
        elif xfo not in ["deny", "sameorigin"]:
            misconfigured.append("X-Frame-Options")
    
    # Check Strict-Transport-Security
    if "strict-transport-security" in header_keys:
        hsts = header_keys["strict-transport-security"].lower()
        if not hsts or hsts.strip() == "":
            misconfigured.append("Strict-Transport-Security")
        else:
            # Check max-age
            max_age_match = re.search(r'max-age=(\d+)', hsts)
            if max_age_match:
                max_age = int(max_age_match.group(1))
                if max_age < 31536000:
                    misconfigured.append("Strict-Transport-Security")
            else:
                misconfigured.append("Strict-Transport-Security")
    
    # Check X-Content-Type-Options
    if "x-content-type-options" in header_keys:
        xcto = header_keys["x-content-type-options"].lower()
        if not xcto or xcto.strip() == "" or xcto != "nosniff":
            misconfigured.append("X-Content-Type-Options")
    
    # Check Referrer-Policy
    if "referrer-policy" in header_keys:
        rp = header_keys["referrer-policy"].lower()
        valid_rp = ["no-referrer", "no-referrer-when-downgrade", "origin", 
                    "origin-when-cross-origin", "same-origin", "strict-origin",
                    "strict-origin-when-cross-origin", "unsafe-url"]
        if not rp or rp.strip() == "" or rp not in valid_rp:
            misconfigured.append("Referrer-Policy")
    
    # Check X-XSS-Protection
    if "x-xss-protection" in header_keys:
        xxss = header_keys["x-xss-protection"].lower()
        if not xxss or xxss.strip() == "":
            misconfigured.append("X-XSS-Protection")
        elif xxss not in ["1; mode=block", "0"]:
            misconfigured.append("X-XSS-Protection")
    
    # Check Permissions-Policy
    if "permissions-policy" in header_keys:
        pp = header_keys["permissions-policy"].lower()
        if not pp or pp.strip() == "":
            misconfigured.append("Permissions-Policy")
        elif "*" in pp and any(feature in pp for feature in ["camera", "microphone", "geolocation", "payment"]):
            misconfigured.append("Permissions-Policy")
    
    return misconfigured

def check_insecure_cookies(response_headers, is_https):
    """Check for insecure cookie configurations."""
    insecure_cookies = []
    header_keys = {k.lower(): v for k, v in response_headers.items()}
    
    # Check all Set-Cookie headers
    set_cookie_values = []
    if "set-cookie" in header_keys:
        value = header_keys["set-cookie"]
        if isinstance(value, list):
            set_cookie_values = value
        else:
            set_cookie_values = [value]
    
    for cookie_header in set_cookie_values:
        cookie_info = parse_cookie(cookie_header)
        
        # Check if cookie is insecure
        is_insecure = False
        if not cookie_info["has_httponly"]:
            is_insecure = True
        if is_https and not cookie_info["has_secure"]:
            is_insecure = True
        if cookie_info["samesite_value"] is None:
            is_insecure = True
        elif cookie_info["samesite_value"].lower() == "none" and not cookie_info["has_secure"]:
            is_insecure = True
        
        if is_insecure:
            insecure_cookies.append(cookie_info)
    
    return insecure_cookies

def check_mixed_content(request_url, response_headers, response_body=""):
    """Check for mixed content issues."""
    if not request_url.startswith("https://"):
        return False
    
    # Check response headers for HTTP URLs
    for header_name, header_value in response_headers.items():
        if isinstance(header_value, list):
            for val in header_value:
                if "http://" in val.lower():
                    return True
        else:
            if "http://" in str(header_value).lower():
                return True
    
    # Check response body (first 10KB)
    if response_body and len(response_body) > 0:
        body_sample = response_body[:10240].lower()
        if "http://" in body_sample:
            return True
    
    return False

def calculate_risk_score(categories, missing_headers_count=0, misconfigured_headers_count=0, insecure_cookies_count=0):
    """Calculate risk score based on issue categories."""
    score = 0
    
    if "missing_header" in categories:
        score += min(15 * missing_headers_count, 60)
    if "misconfigured_header" in categories:
        score += min(20 * misconfigured_headers_count, 60)
    if "insecure_cookie" in categories:
        score += 25 * insecure_cookies_count
    if "mixed_content" in categories:
        score += 30
    if "weak_cipher" in categories:
        score += 40
    
    # Bonus for multiple categories
    if len(categories) > 1:
        score += min(10 * (len(categories) - 1), 20)
    
    return min(score, 100)

def get_severity(risk_score):
    """Get severity level from risk score."""
    if risk_score >= 70:
        return "critical"
    elif risk_score >= 50:
        return "high"
    elif risk_score >= 30:
        return "medium"
    else:
        return "low"

def parse_pcap(pcap_file):
    """Parse PCAP file and extract HTTP/HTTPS packets."""
    requests = []
    responses = []
    connections = {}  # Track TCP connections
    
    with open(pcap_file, 'rb') as f:
        # Read PCAP global header (24 bytes)
        magic = struct.unpack('<I', f.read(4))[0]
        version_major = struct.unpack('<H', f.read(2))[0]
        version_minor = struct.unpack('<H', f.read(2))[0]
        timezone = struct.unpack('<I', f.read(4))[0]
        sigfigs = struct.unpack('<I', f.read(4))[0]
        snaplen = struct.unpack('<I', f.read(4))[0]
        network = struct.unpack('<I', f.read(4))[0]
        
        while True:
            # Read packet header (16 bytes)
            header = f.read(16)
            if len(header) < 16:
                break
            
            ts_sec, ts_usec, incl_len, orig_len = struct.unpack('<IIII', header)
            timestamp = ts_sec + ts_usec / 1000000.0
            
            # Read packet data
            packet_data = f.read(incl_len)
            if len(packet_data) < incl_len:
                break
            
            # Parse Ethernet header (14 bytes)
            if len(packet_data) < 14:
                continue
            eth_type = struct.unpack('!H', packet_data[12:14])[0]
            
            if eth_type != 0x0800:  # Not IPv4
                continue
            
            # Parse IP header
            if len(packet_data) < 34:
                continue
            ip_header_start = 14
            ip_ver_ihl = packet_data[ip_header_start]
            ip_ihl = (ip_ver_ihl & 0x0F) * 4  # IP header length in bytes
            if ip_ihl < 20:
                ip_ihl = 20  # Minimum IP header length
            if len(packet_data) < ip_header_start + ip_ihl:
                continue
            ip_header = packet_data[ip_header_start:ip_header_start + ip_ihl]
            ip_proto = ip_header[9]
            ip_src = '.'.join(map(str, ip_header[12:16]))
            ip_dst = '.'.join(map(str, ip_header[16:20]))
            
            if ip_proto != 6:  # Not TCP
                continue
            
            # Parse TCP header
            tcp_offset = ip_header_start + ip_ihl
            if len(packet_data) < tcp_offset + 20:
                continue
            tcp_header = packet_data[tcp_offset:tcp_offset+20]
            tcp_sport = struct.unpack('!H', tcp_header[0:2])[0]
            tcp_dport = struct.unpack('!H', tcp_header[2:4])[0]
            tcp_data_offset = ((tcp_header[12] >> 4) & 0x0F) * 4
            if tcp_data_offset < 20:
                tcp_data_offset = 20  # Minimum TCP header length
            tcp_flags = tcp_header[13]
            
            # Extract TCP payload
            payload_start = tcp_offset + tcp_data_offset
            if len(packet_data) >= payload_start:
                tcp_payload = packet_data[payload_start:]
                
                # Try to parse HTTP from TCP payload
                try:
                    http_data = tcp_payload.decode('utf-8', errors='ignore')
                    
                    # Check if it's HTTP request
                    if http_data.startswith(('GET ', 'POST ', 'PUT ', 'DELETE ', 'HEAD ', 'OPTIONS ', 'PATCH ')):
                        # Parse HTTP request
                        lines = http_data.split('\r\n')
                        if lines:
                            request_line = lines[0].split()
                            if len(request_line) >= 3:
                                method = request_line[0]
                                path = request_line[1]
                                version = request_line[2]
                                
                                # Parse headers
                                headers = parse_http_headers(http_data)
                                hostname = headers.get('host', '').split(':')[0]
                                
                                # Build full URL
                                protocol = "https://" if tcp_dport == 443 or tcp_sport == 443 else "http://"
                                url = f"{protocol}{hostname}{path}"
                                
                                timestamp_iso = datetime.fromtimestamp(timestamp).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
                                
                                requests.append({
                                    "method": method,
                                    "url": url,
                                    "hostname": hostname,
                                    "path": path,
                                    "version": version,
                                    "headers": headers,
                                    "src_ip": ip_src,
                                    "dst_ip": ip_dst,
                                    "src_port": tcp_sport,
                                    "dst_port": tcp_dport,
                                    "timestamp": timestamp_iso
                                })
                    
                    # Check if it's HTTP response
                    elif http_data.startswith('HTTP/'):
                        # Parse HTTP response
                        lines = http_data.split('\r\n')
                        if lines:
                            status_line = lines[0].split(' ', 2)
                            if len(status_line) >= 3:
                                version = status_line[0]
                                status_code = int(status_line[1])
                                status_phrase = status_line[2]
                                
                                # Parse headers
                                headers = parse_http_headers(http_data)
                                
                                # Extract body if present
                                body = ""
                                if '\r\n\r\n' in http_data:
                                    body = http_data.split('\r\n\r\n', 1)[1]
                                
                                timestamp_iso = datetime.fromtimestamp(timestamp).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
                                
                                responses.append({
                                    "status_code": status_code,
                                    "status_phrase": status_phrase,
                                    "headers": headers,
                                    "body": body,
                                    "src_ip": ip_src,
                                    "dst_ip": ip_dst,
                                    "src_port": tcp_sport,
                                    "dst_port": tcp_dport,
                                    "timestamp": timestamp_iso,
                                    "is_https": tcp_dport == 443 or tcp_sport == 443
                                })
                except:
                    pass
    
    return requests, responses

def main():
    pcap_file = "/app/http_traffic.pcap"
    
    # Parse HTTP/HTTPS packets
    requests, responses = parse_pcap(pcap_file)
    
    security_issues = []
    domain_stats = defaultdict(lambda: {
        "missing_headers": set(),
        "misconfigured_headers": set(),
        "insecure_cookies_count": 0,
        "mixed_content_detected": False,
        "weak_cipher_detected": False,
        "total_issues": 0
    })
    
    # Process responses to detect security issues
    for resp in responses:
        # Find matching request
        matching_request = None
        for req in requests:
            if (req["src_ip"] == resp["dst_ip"] and 
                req["dst_ip"] == resp["src_ip"] and
                abs(req["src_port"] - resp["dst_port"]) < 2):  # Allow for port variations
                matching_request = req
                break
        
        if not matching_request:
            # Create a minimal request from response data
            hostname = resp["headers"].get('host', 'unknown.com').split(':')[0] if resp["headers"].get('host') else 'unknown.com'
            matching_request = {
                "method": "GET",
                "url": f"https://{hostname}/" if resp["is_https"] else f"http://{hostname}/",
                "hostname": hostname,
                "path": "/",
                "version": "HTTP/1.1",
                "headers": {},
                "src_ip": resp["dst_ip"],
                "dst_ip": resp["src_ip"],
                "src_port": resp["dst_port"],
                "dst_port": resp["src_port"],
                "timestamp": resp["timestamp"]
            }
        
        hostname = matching_request.get("hostname", "unknown.com")
        response_headers = resp.get("headers", {})
        is_https = resp.get("is_https", False)
        
        categories = []
        missing_headers = check_missing_headers(response_headers)
        misconfigured_headers = check_misconfigured_headers(response_headers)
        insecure_cookies = check_insecure_cookies(response_headers, is_https)
        has_mixed_content = check_mixed_content(matching_request["url"], response_headers, resp.get("body", ""))
        
        if missing_headers:
            categories.append("missing_header")
            for header in missing_headers:
                domain_stats[hostname]["missing_headers"].add(header)
        
        if misconfigured_headers:
            categories.append("misconfigured_header")
            for header in misconfigured_headers:
                domain_stats[hostname]["misconfigured_headers"].add(header)
        
        if insecure_cookies:
            categories.append("insecure_cookie")
            domain_stats[hostname]["insecure_cookies_count"] += len(insecure_cookies)
        
        if has_mixed_content:
            categories.append("mixed_content")
            domain_stats[hostname]["mixed_content_detected"] = True
        
        if categories:
            domain_stats[hostname]["total_issues"] += 1
            
            # Calculate risk score
            risk_score = calculate_risk_score(
                categories,
                len(missing_headers),
                len(misconfigured_headers),
                len(insecure_cookies)
            )
            severity = get_severity(risk_score)
            
            # Build details
            details_parts = []
            if "missing_header" in categories:
                details_parts.append(f"Missing security headers: {', '.join(missing_headers)}")
            if "misconfigured_header" in categories:
                details_parts.append(f"Misconfigured security headers: {', '.join(misconfigured_headers)}")
            if "insecure_cookie" in categories:
                details_parts.append(f"Insecure cookie configuration detected: {len(insecure_cookies)} cookie(s) missing required security flags")
            if "mixed_content" in categories:
                details_parts.append("Mixed content detected: HTTPS page loads HTTP resources")
            
            details = ". ".join(details_parts) if details_parts else "Security issue detected."
            
            # Build recommendations
            rec_parts = []
            if "missing_header" in categories:
                rec_parts.append("Add missing security headers to all HTTP responses.")
            if "misconfigured_header" in categories:
                rec_parts.append("Fix misconfigured security header values according to security best practices.")
            if "insecure_cookie" in categories:
                rec_parts.append("Set HttpOnly and Secure flags on all cookies. Use SameSite=Strict or SameSite=Lax.")
            if "mixed_content" in categories:
                rec_parts.append("Replace all HTTP resource URLs with HTTPS URLs.")
            
            recommendations = " ".join(rec_parts) if rec_parts else "Review security configuration."
            
            issue = {
                "request_method": matching_request["method"],
                "request_url": matching_request["url"],
                "hostname": hostname,
                "request_path": matching_request["path"],
                "http_version": matching_request["version"],
                "response_status_code": resp["status_code"],
                "response_status_message": resp["status_phrase"],
                "request_headers": matching_request["headers"],
                "response_headers": response_headers,
                "source_ip": matching_request["src_ip"],
                "destination_ip": matching_request["dst_ip"],
                "source_port": matching_request["src_port"],
                "destination_port": matching_request["dst_port"],
                "timestamp": matching_request["timestamp"],
                "issue_categories": list(set(categories)),
                "risk_score": risk_score,
                "severity": severity,
                "details": details,
                "recommendations": recommendations
            }
            
            # Add cookie_info if insecure_cookie
            if "insecure_cookie" in categories and insecure_cookies:
                issue["cookie_info"] = insecure_cookies[0]  # Use first insecure cookie
            
            security_issues.append(issue)
    
    # Calculate domain compliance scores
    domain_compliance = []
    for hostname, stats in domain_stats.items():
        total_issues = stats["total_issues"]
        compliance_score = max(0, 100 - (total_issues * 10))
        
        domain_compliance.append({
            "hostname": hostname,
            "compliance_score": compliance_score,
            "total_issues": total_issues,
            "missing_headers": list(stats["missing_headers"]),
            "misconfigured_headers": list(stats["misconfigured_headers"]),
            "insecure_cookies_count": stats["insecure_cookies_count"],
            "mixed_content_detected": stats["mixed_content_detected"],
            "weak_cipher_detected": stats["weak_cipher_detected"]
        })
    
    # Calculate summary counts
    missing_header_count = sum(1 for i in security_issues if "missing_header" in i["issue_categories"])
    misconfigured_header_count = sum(1 for i in security_issues if "misconfigured_header" in i["issue_categories"])
    insecure_cookie_count = sum(1 for i in security_issues if "insecure_cookie" in i["issue_categories"])
    mixed_content_count = sum(1 for i in security_issues if "mixed_content" in i["issue_categories"])
    weak_cipher_count = sum(1 for i in security_issues if "weak_cipher" in i["issue_categories"])
    
    critical_count = len([i for i in security_issues if i["severity"] == "critical"])
    high_count = len([i for i in security_issues if i["severity"] == "high"])
    medium_count = len([i for i in security_issues if i["severity"] == "medium"])
    low_count = len([i for i in security_issues if i["severity"] == "low"])
    
    # Create report
    report = {
        "summary": {
            "total_requests": len(requests),
            "total_responses": len(responses),
            "total_domains": len(domain_stats),
            "missing_header_issues": missing_header_count,
            "misconfigured_header_issues": misconfigured_header_count,
            "insecure_cookie_issues": insecure_cookie_count,
            "mixed_content_issues": mixed_content_count,
            "weak_cipher_issues": weak_cipher_count,
            "total_security_issues": len(security_issues),
            "critical_severity": critical_count,
            "high_severity": high_count,
            "medium_severity": medium_count,
            "low_severity": low_count
        },
        "domain_compliance": domain_compliance,
        "security_issues": security_issues
    }
    
    # Write report
    with open("/app/security_header_report.json", "w") as f:
        json.dump(report, f, indent=2)

if __name__ == "__main__":
    main()
EOF

chmod +x /app/analyze_http_security.py
python3 /app/analyze_http_security.py
