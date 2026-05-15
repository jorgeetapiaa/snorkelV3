# HTTP/HTTPS Security Header Audit Task

You are given a PCAP (Packet Capture) file containing HTTP and HTTPS network traffic at `/app/http_traffic.pcap`. Your task is to perform a comprehensive security audit by analyzing HTTP request/response headers to detect missing or misconfigured security controls, insecure cookie configurations, mixed content issues, and weak cipher suites in HTTPS connections.

**Task Complexity**: This is a **hard difficulty** task that requires:
- Deep understanding of PCAP file format and binary parsing
- Comprehensive knowledge of HTTP/HTTPS protocol structure (headers, cookies, TLS handshakes)
- Implementation of multiple security header validation algorithms
- Accurate extraction of HTTP headers, cookie attributes, and TLS cipher information
- Handling of complex edge cases (compressed HTTP, chunked encoding, malformed packets, missing headers)
- Comprehensive analysis of all HTTP/HTTPS messages to detect security issues across multiple categories

The task involves analyzing HTTP/HTTPS traffic to detect multiple categories of security vulnerabilities, including missing security headers, misconfigured header values, insecure cookie settings, mixed content violations, and weak TLS cipher suites.

## Input File

- `/app/http_traffic.pcap` - A packet capture file containing HTTP and HTTPS request/response traffic

**PCAP File Contents**: The PCAP file contains HTTP/HTTPS traffic with multiple requests and responses from different domains. Your analysis should identify security issues across different categories as described below.

## Task

Write a Python script that analyzes the PCAP file using either `tshark` (Wireshark command-line tool) or `scapy` library to detect the following HTTP/HTTPS security vulnerability categories:

### 1. Missing Security Headers

For each HTTP response, check for the presence of the following security headers. Flag as "missing_header" if the header is **completely absent** from the response:

- **Content-Security-Policy (CSP)**: Must be present in responses
- **X-Frame-Options**: Must be present in responses
- **Strict-Transport-Security (HSTS)**: Must be present in HTTPS responses (responses over TLS/SSL)
- **X-Content-Type-Options**: Must be present in responses
- **Referrer-Policy**: Must be present in responses
- **X-XSS-Protection**: Must be present in responses (legacy but still checked)
- **Permissions-Policy** (formerly Feature-Policy): Must be present in responses

**Detection Rule**: A header is considered missing if it does not appear in the HTTP response headers at all. Case-insensitive header name matching should be used (e.g., "content-security-policy", "Content-Security-Policy", "CONTENT-SECURITY-POLICY" are all valid).

### 2. Misconfigured Security Headers

Even if a security header is present, it may be misconfigured. Flag as "misconfigured_header" if the header value does not meet security best practices:

- **Content-Security-Policy**: Flag as misconfigured if:
  - The value contains `'unsafe-inline'` in script-src or style-src directives
  - The value contains `'unsafe-eval'` in script-src directive
  - The value contains `*` (wildcard) in default-src, script-src, or connect-src directives
  - The value is empty or contains only whitespace

- **X-Frame-Options**: Flag as misconfigured if:
  - The value is not exactly "DENY" or "SAMEORIGIN" (case-insensitive)
  - The value is empty or contains invalid values like "ALLOWFROM" (deprecated)

- **Strict-Transport-Security**: Flag as misconfigured if:
  - The `max-age` directive is missing or less than 31536000 (1 year in seconds)
  - The value does not include `includeSubDomains` directive (recommended but not required)
  - The value is empty or malformed

- **X-Content-Type-Options**: Flag as misconfigured if:
  - The value is not exactly "nosniff" (case-insensitive)
  - The value is empty

- **Referrer-Policy**: Flag as misconfigured if:
  - The value is not one of: "no-referrer", "no-referrer-when-downgrade", "origin", "origin-when-cross-origin", "same-origin", "strict-origin", "strict-origin-when-cross-origin", "unsafe-url" (case-insensitive)
  - The value is empty

- **X-XSS-Protection**: Flag as misconfigured if:
  - The value is not "1; mode=block" or "0" (case-insensitive)
  - The value is empty

- **Permissions-Policy**: Flag as misconfigured if:
  - The value contains `*` (wildcard) for sensitive features like "camera", "microphone", "geolocation", "payment"
  - The value is empty

### 3. Insecure Cookie Configurations

Extract all `Set-Cookie` headers from HTTP responses and flag as "insecure_cookie" if **any** of the following conditions are met:

- **Missing HttpOnly flag**: The cookie does not have the `HttpOnly` attribute (case-insensitive)
- **Missing Secure flag**: The cookie is set over HTTPS but does not have the `Secure` attribute (case-insensitive)
- **Missing SameSite attribute**: The cookie does not have a `SameSite` attribute, OR the `SameSite` value is "None" without the `Secure` flag
- **SameSite=None without Secure**: The cookie has `SameSite=None` but is missing the `Secure` flag

**Detection Rules**:
- Parse each `Set-Cookie` header value to extract cookie name, value, and attributes
- Check for presence of `HttpOnly`, `Secure`, and `SameSite` attributes (case-insensitive)
- For HTTPS responses, cookies MUST have the `Secure` flag
- Cookies should have `SameSite=Strict` or `SameSite=Lax` (not `None` unless `Secure` is also present)

### 4. Mixed Content Issues

Flag as "mixed_content" if an HTTPS page loads HTTP resources. Detection criteria:

- **HTTP resources over HTTPS**: If the main page is served over HTTPS (TLS/SSL), but the response contains references to HTTP resources in:
  - `Content-Security-Policy` header with `http://` URLs in directives
  - HTML content (if extractable) with `http://` URLs for scripts, stylesheets, images, or other resources
  - Response body contains `http://` URLs (check first 10KB of response body if available)

**Detection Rule**: Extract the protocol from the request URL (http:// vs https://). If the request is HTTPS, check response headers and body for any `http://` URLs. Flag as mixed content if found.

### 5. Weak Cipher Suites in HTTPS

For HTTPS connections (TLS/SSL), extract and analyze the cipher suite used. Flag as "weak_cipher" if:

- The cipher suite uses **RC4** algorithm (deprecated and insecure)
- The cipher suite uses **MD5** or **SHA1** for MAC (Message Authentication Code)
- The cipher suite uses **DES**, **3DES**, or **IDEA** encryption algorithms
- The TLS version is **SSLv2** or **SSLv3** (deprecated protocols)
- The cipher suite key length is less than **128 bits** for symmetric encryption

**Detection Rule**: Extract cipher suite information from TLS handshake packets in the PCAP. Common weak cipher suites include:
- Cipher suites containing "RC4"
- Cipher suites containing "MD5" or "SHA"
- Cipher suites with key length < 128 bits
- TLS versions SSLv2 (0x0002) or SSLv3 (0x0300)

**Note**: TLS 1.0 and 1.1 are also considered weak but are not required to be flagged for this task. Focus on the cipher suite algorithms listed above.

## Security Issue Identification

For each detected security issue, extract:

- Request method (GET, POST, PUT, DELETE, etc.)
- Request URL (full URL including protocol, hostname, path, query string)
- Hostname (extracted from URL or Host header)
- Request path (path component of URL)
- HTTP version (HTTP/1.0, HTTP/1.1, HTTP/2, HTTP/3)
- Response status code (200, 404, 500, etc.)
- Response status message (OK, Not Found, etc.)
- Request headers (all headers as key-value pairs)
- Response headers (all headers as key-value pairs)
- Cookie information (for insecure cookie issues: cookie name, domain, path, attributes)
- TLS information (for weak cipher issues: TLS version, cipher suite name, key length)
- Timestamp of the request/response
- Source IP address (client IP)
- Destination IP address (server IP)
- Source port
- Destination port
- Risk score (0-100, calculated based on vulnerability severity)
- Severity level ("critical", "high", "medium", "low")
- Issue category (one or more: "missing_header", "misconfigured_header", "insecure_cookie", "mixed_content", "weak_cipher")
- Compliance score per domain (0-100, calculated as percentage of security requirements met)

**CRITICAL REQUIREMENT - Mandatory Domain Detection**: The PCAP file contains HTTP/HTTPS traffic from exactly five specific hostnames. Your analysis **MUST** detect and report security issues for **ALL five** of the following hostnames. This is a mandatory requirement - your report must include at least one security issue for each of these hostnames:

- example.com (MANDATORY - must have at least one security issue)
- test-site.org (MANDATORY - must have at least one security issue)
- demo.example.net (MANDATORY - must have at least one security issue)
- secure-app.io (MANDATORY - must have at least one security issue)
- api.service.com (MANDATORY - must have at least one security issue)

**Failure to detect security issues for all five hostnames will result in test failure.** Extract hostnames directly from HTTP Host headers or request URLs in the PCAP file. Each of these hostnames has at least one HTTP/HTTPS response in the PCAP that meets one or more of the security vulnerability criteria described above.

**Mandatory Report Requirements**:
- Your report **MUST** identify at least 5 security issues from the PCAP file
- Your report **MUST** include security issues from all five hostnames listed above (example.com, test-site.org, demo.example.net, secure-app.io, api.service.com)
- At least one security issue **MUST** have multiple issue categories (e.g., both "missing_header" and "insecure_cookie")
- All data (hostnames, URLs, status codes, headers, timestamps) **MUST** be extracted directly from the PCAP file packets through byte-level parsing, not hardcoded or guessed
- You **MUST** correctly parse HTTP headers, cookies, and TLS handshakes from the PCAP file
- You **MUST** match HTTP requests with their corresponding responses using connection tracking (IP/port pairs, TCP sequence numbers, or HTTP/2 stream IDs)
- You **MUST** handle all edge cases: missing responses, malformed packets, compressed content, chunked encoding, and variable-length fields

## Output Format

Generate a JSON report at `/app/security_header_report.json` with the following exact structure:

```json
{
  "summary": {
    "total_requests": <integer>,
    "total_responses": <integer>,
    "total_domains": <integer>,
    "missing_header_issues": <integer>,
    "misconfigured_header_issues": <integer>,
    "insecure_cookie_issues": <integer>,
    "mixed_content_issues": <integer>,
    "weak_cipher_issues": <integer>,
    "total_security_issues": <integer>,
    "critical_severity": <integer>,
    "high_severity": <integer>,
    "medium_severity": <integer>,
    "low_severity": <integer>
  },
  "domain_compliance": [
    {
      "hostname": "<string>",
      "compliance_score": <integer>,
      "total_issues": <integer>,
      "missing_headers": [<string>, ...],
      "misconfigured_headers": [<string>, ...],
      "insecure_cookies_count": <integer>,
      "mixed_content_detected": <boolean>,
      "weak_cipher_detected": <boolean>
    }
  ],
  "security_issues": [
    {
      "request_method": "<string>",
      "request_url": "<string>",
      "hostname": "<string>",
      "request_path": "<string>",
      "http_version": "<string>",
      "response_status_code": <integer>,
      "response_status_message": "<string>",
      "request_headers": {<key>: <value>, ...},
      "response_headers": {<key>: <value>, ...},
      "source_ip": "<IPv4 address>",
      "destination_ip": "<IPv4 address>",
      "source_port": <integer>,
      "destination_port": <integer>,
      "timestamp": "<ISO 8601 timestamp>",
      "issue_categories": ["<category>", ...],
      "risk_score": <integer>,
      "severity": "<string>",
      "details": "<description of the security issue>",
      "recommendations": "<recommended mitigation actions>",
      "cookie_info": {
        "name": "<string>",
        "domain": "<string>",
        "path": "<string>",
        "has_httponly": <boolean>,
        "has_secure": <boolean>,
        "samesite_value": "<string>"
      },
      "tls_info": {
        "tls_version": "<string>",
        "cipher_suite": "<string>",
        "key_length": <integer>
      }
    }
  ]
}
```

### Field Specifications

- `total_requests`: Total number of HTTP requests detected in the PCAP
- `total_responses`: Total number of HTTP responses detected in the PCAP
- `total_domains`: Total number of unique hostnames in the traffic
- `missing_header_issues`: Count of responses with missing security headers
- `misconfigured_header_issues`: Count of responses with misconfigured security headers
- `insecure_cookie_issues`: Count of insecure cookie configurations detected
- `mixed_content_issues`: Count of mixed content violations detected
- `weak_cipher_issues`: Count of weak cipher suite detections
- `total_security_issues`: Total number of unique security issues detected
- `critical_severity` / `high_severity` / `medium_severity` / `low_severity`: Counts by severity level
- `hostname`: The hostname extracted from Host header or URL (e.g., "example.com")
- `compliance_score`: Integer from 0-100 calculated as: 100 - (total_issues * 10), minimum 0
- `missing_headers`: Array of security header names that are missing (e.g., ["Content-Security-Policy", "X-Frame-Options"])
- `misconfigured_headers`: Array of security header names that are misconfigured (e.g., ["X-Frame-Options"])
- `insecure_cookies_count`: Number of insecure cookies detected for this domain
- `mixed_content_detected`: Boolean indicating if mixed content was detected
- `weak_cipher_detected`: Boolean indicating if weak cipher suite was detected
- `request_method`: HTTP method (e.g., "GET", "POST", "PUT")
- `request_url`: Full URL including protocol, hostname, path, query string
- `request_path`: Path component of URL (e.g., "/api/users")
- `http_version`: HTTP version string. Must be exactly one of: "HTTP/1.0", "HTTP/1.1", "HTTP/2", or "HTTP/3" (case-sensitive)
- `response_status_code`: HTTP status code (e.g., 200, 404, 500)
- `response_status_message`: HTTP status message (e.g., "OK", "Not Found")
- `request_headers`: Dictionary of request headers (key-value pairs, case-insensitive keys normalized to lowercase)
- `response_headers`: Dictionary of response headers (key-value pairs, case-insensitive keys normalized to lowercase)
- `source_ip` / `destination_ip`: IPv4 addresses as strings (e.g., "192.168.1.1")
- `source_port` / `destination_port`: Port numbers as integers
- `timestamp`: ISO 8601 format timestamp from packet capture (e.g., "2024-01-15T10:30:45.123456Z"). The timestamp year must be between 2020 and 2030 (inclusive) as it represents packet capture time.
- `issue_categories`: Array of issue types found: "missing_header", "misconfigured_header", "insecure_cookie", "mixed_content", "weak_cipher"
- `risk_score`: Integer from 0-100 calculated as:
  - Missing security header: +15 points per missing header (max +60 for 4+ headers)
  - Misconfigured security header: +20 points per misconfigured header (max +60 for 3+ headers)
  - Insecure cookie: +25 points per insecure cookie
  - Mixed content: +30 points
  - Weak cipher suite: +40 points
  - Multiple categories: +10 points per additional category (max +20)
  - Maximum score is 100 (cap at 100 if sum exceeds)
- `severity`: One of "critical" (risk_score >= 70), "high" (50-69), "medium" (30-49), "low" (<30)
- `details`: Human-readable description of all security issues found
- `recommendations`: Recommended mitigation actions
- `cookie_info`: Object containing cookie details (only present for insecure_cookie issues):
  - `name`: Cookie name
  - `domain`: Cookie domain attribute
  - `path`: Cookie path attribute
  - `has_httponly`: Boolean indicating if HttpOnly flag is present
  - `has_secure`: Boolean indicating if Secure flag is present
  - `samesite_value`: SameSite attribute value ("Strict", "Lax", "None", or null if missing)
- `tls_info`: Object containing TLS details (only present for weak_cipher issues):
  - `tls_version`: TLS version string (e.g., "TLSv1.2", "TLSv1.3", "SSLv3")
  - `cipher_suite`: Cipher suite name (e.g., "TLS_RSA_WITH_RC4_128_SHA")
  - `key_length`: Key length in bits (e.g., 128, 256)

**Note**: The `cookie_info` field should only be present in security issues where "insecure_cookie" is in `issue_categories`. Similarly, `tls_info` should only be present where "weak_cipher" is in `issue_categories`. For other issue types, these fields should be omitted (not included as null).

## Edge Cases and Complex Scenarios

**MANDATORY Edge Case Handling**: Your solution must correctly handle all of the following scenarios:

- **Missing Responses**: If a request has no corresponding response in the PCAP, you must still include it in the report if it matches security criteria (e.g., HTTP request over HTTPS connection indicating mixed content). Extract all available data from the request packet.
- **Missing Headers**: If a response is missing required security headers, include it in the report with empty arrays for missing headers list.
- **Malformed HTTP Packets**: Handle malformed HTTP packets gracefully by skipping them and continuing analysis. Do not crash on invalid data.
- **HTTP Compression**: Correctly parse HTTP responses that use compression (gzip, deflate, br). You may need to decompress the response body to check for mixed content.
- **Chunked Encoding**: Handle HTTP responses with chunked transfer encoding correctly.
- **HTTP/2 and HTTP/3**: If the PCAP contains HTTP/2 or HTTP/3 traffic, extract headers and match requests with responses using stream IDs or connection tracking.
- **Multiple Security Categories**: Multiple security categories can apply to a single response - include all applicable categories in the `issue_categories` array (e.g., a response can have both "missing_header" and "insecure_cookie").
- **Timestamp Extraction**: Timestamps must be extracted from PCAP packet headers (ts_sec and ts_usec fields), not from HTTP messages or hardcoded values.
- **Request-Response Matching**: Correctly match HTTP requests with responses using TCP connection tracking (IP/port pairs, sequence numbers) or HTTP/2 stream IDs. Handle cases where responses may be missing or requests may have no responses.
- **Empty PCAP Handling**: If no security issues are found (should not happen given the PCAP contents), `security_issues` should be an empty array `[]`, not `null`.
- **Cookie Parsing**: Correctly parse `Set-Cookie` header values, handling quoted values, attributes, and edge cases like cookies without values.
- **TLS Handshake Parsing**: Extract cipher suite information from TLS ClientHello and ServerHello messages in the PCAP. Handle both TLS 1.2 and TLS 1.3 handshakes.

## Requirements

- Use Python 3.13
- You may use either `tshark` (via subprocess) or `scapy` library for PCAP parsing
- If using `tshark`, ensure it's installed in the environment
- The script should be executable and produce the output file at `/app/security_header_report.json`
- **MANDATORY: All data must be extracted from the PCAP file through byte-level parsing**: IP addresses, ports, hostnames, URLs, status codes, headers, timestamps, and cookie/TLS information must be parsed from the actual network packets by reading binary data at specific byte offsets, not hardcoded or guessed
- **MANDATORY: HTTP protocol parsing must extract data from HTTP headers and payloads correctly**: You must parse HTTP message structures, including handling chunked encoding, compression, and variable-length fields
- **MANDATORY: The solution must parse the PCAP file format correctly**: Parse PCAP global header (magic number 0xA1B2C3D4 at offset 0), packet headers (timestamps at offsets 0 and 4), Ethernet frames, IP headers, TCP/UDP headers, and HTTP/TLS message structures
- **MANDATORY: Request-Response Matching**: You must correctly match HTTP requests with their corresponding responses by:
  - Matching TCP connection tuples (source IP, source port, destination IP, destination port)
  - Tracking TCP sequence numbers and acknowledgment numbers
  - For HTTP/2, matching stream IDs
  - Handling cases where responses may be missing or requests may have no responses
- **MANDATORY: Comprehensive Analysis**: Your analysis must examine every HTTP/HTTPS packet in the PCAP file and apply all detection criteria to identify security issues. Do not skip packets or use shortcuts.

## Technical Analysis Requirements

**This task requires deep PCAP and HTTP/HTTPS protocol analysis. Simple pattern matching or hardcoded values will not suffice. The task is designed to be challenging and requires:**

1. **Comprehensive binary protocol parsing** - You must parse PCAP, TCP/IP, HTTP, and TLS structures at the byte level
2. **Complex state management** - Track HTTP connections, match requests with responses, and extract headers correctly
3. **Multiple detection algorithms** - Implement security header validation, cookie parsing, mixed content detection, and TLS cipher analysis
4. **Edge case handling** - Handle missing data, malformed packets, compression, chunked encoding, and variable-length fields
5. **Accurate data extraction** - Extract all required fields from binary structures without errors

**The task is NOT trivial** - it requires implementing multiple detection algorithms, parsing complex binary protocols, and correctly matching requests with responses across the entire PCAP file.

## Example Output

```json
{
  "summary": {
    "total_requests": 50,
    "total_responses": 48,
    "total_domains": 5,
    "missing_header_issues": 12,
    "misconfigured_header_issues": 8,
    "insecure_cookie_issues": 5,
    "mixed_content_issues": 2,
    "weak_cipher_issues": 1,
    "total_security_issues": 15,
    "critical_severity": 2,
    "high_severity": 5,
    "medium_severity": 6,
    "low_severity": 2
  },
  "domain_compliance": [
    {
      "hostname": "example.com",
      "compliance_score": 60,
      "total_issues": 4,
      "missing_headers": ["Content-Security-Policy", "X-Frame-Options"],
      "misconfigured_headers": ["Strict-Transport-Security"],
      "insecure_cookies_count": 1,
      "mixed_content_detected": false,
      "weak_cipher_detected": false
    }
  ],
  "security_issues": [
    {
      "request_method": "GET",
      "request_url": "https://example.com/api/data",
      "hostname": "example.com",
      "request_path": "/api/data",
      "http_version": "HTTP/1.1",
      "response_status_code": 200,
      "response_status_message": "OK",
      "request_headers": {
        "host": "example.com",
        "user-agent": "Mozilla/5.0",
        "accept": "application/json"
      },
      "response_headers": {
        "content-type": "application/json",
        "set-cookie": "sessionid=abc123; Path=/"
      },
      "source_ip": "192.168.1.10",
      "destination_ip": "10.0.0.5",
      "source_port": 54321,
      "destination_port": 443,
      "timestamp": "2024-01-15T10:30:45.123456Z",
      "issue_categories": ["missing_header", "insecure_cookie"],
      "risk_score": 55,
      "severity": "high",
      "details": "Missing security headers: Content-Security-Policy, X-Frame-Options. Insecure cookie 'sessionid' missing HttpOnly and Secure flags.",
      "recommendations": "Add Content-Security-Policy and X-Frame-Options headers. Set HttpOnly and Secure flags on all cookies served over HTTPS.",
      "cookie_info": {
        "name": "sessionid",
        "domain": "example.com",
        "path": "/",
        "has_httponly": false,
        "has_secure": false,
        "samesite_value": null
      }
    }
  ]
}
```

