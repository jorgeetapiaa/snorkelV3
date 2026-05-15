#!/usr/bin/env python3
"""Generate a sample PCAP file with HTTP/HTTPS traffic for testing."""

import struct
import socket
from datetime import datetime

def write_pcap_header(f):
    """Write PCAP global header (24 bytes)."""
    # Magic number (0xA1B2C3D4 for little-endian)
    f.write(struct.pack('<I', 0xA1B2C3D4))
    # Version major (2)
    f.write(struct.pack('<H', 2))
    # Version minor (4)
    f.write(struct.pack('<H', 4))
    # Timezone (0 = UTC)
    f.write(struct.pack('<I', 0))
    # Sigfigs (0)
    f.write(struct.pack('<I', 0))
    # Snaplen (65535)
    f.write(struct.pack('<I', 65535))
    # Network type (1 = Ethernet)
    f.write(struct.pack('<I', 1))

def write_packet(f, packet_data, timestamp=None):
    """Write a PCAP packet."""
    if timestamp is None:
        timestamp = datetime.now().timestamp()
    
    ts_sec = int(timestamp)
    ts_usec = int((timestamp - ts_sec) * 1000000)
    
    # Packet header (16 bytes)
    incl_len = len(packet_data)
    orig_len = incl_len
    
    f.write(struct.pack('<I', ts_sec))
    f.write(struct.pack('<I', ts_usec))
    f.write(struct.pack('<I', incl_len))
    f.write(struct.pack('<I', orig_len))
    
    # Packet data
    f.write(packet_data)

def create_ethernet_ip_tcp_packet(src_ip, dst_ip, src_port, dst_port, tcp_data):
    """Create Ethernet + IP + TCP packet."""
    # Ethernet header (14 bytes)
    eth_dst = b'\x00\x00\x00\x00\x00\x00'  # Dummy MAC
    eth_src = b'\x00\x00\x00\x00\x00\x00'  # Dummy MAC
    eth_type = struct.pack('!H', 0x0800)  # IPv4
    eth_header = eth_dst + eth_src + eth_type
    
    # IP header (20 bytes)
    ip_ver_ihl = 0x45  # Version 4, IHL 5
    ip_tos = 0
    ip_tot_len = 20 + 20 + len(tcp_data)  # IP + TCP headers + data
    ip_id = 0
    ip_flags_frag = 0
    ip_ttl = 64
    ip_proto = 6  # TCP
    ip_checksum = 0
    ip_src = socket.inet_aton(src_ip)
    ip_dst = socket.inet_aton(dst_ip)
    
    ip_header = struct.pack('!BBHHHBB', ip_ver_ihl, ip_tos, ip_tot_len, ip_id, ip_flags_frag, ip_ttl, ip_proto)
    ip_header += struct.pack('!H', ip_checksum)
    ip_header += ip_src
    ip_header += ip_dst
    
    # TCP header (20 bytes)
    tcp_sport = struct.pack('!H', src_port)
    tcp_dport = struct.pack('!H', dst_port)
    tcp_seq = struct.pack('!I', 0)
    tcp_ack = struct.pack('!I', 0)
    tcp_data_offset_reserved_flags = struct.pack('!BB', 0x50, 0x10)  # Data offset 5, flags (ACK)
    tcp_window = struct.pack('!H', 8192)
    tcp_checksum = struct.pack('!H', 0)
    tcp_urgent = struct.pack('!H', 0)
    
    tcp_header = tcp_sport + tcp_dport + tcp_seq + tcp_ack + tcp_data_offset_reserved_flags + tcp_window + tcp_checksum + tcp_urgent
    
    return eth_header + ip_header + tcp_header + tcp_data

def create_http_request(hostname, path="/", method="GET"):
    """Create HTTP request."""
    http_request = f"{method} {path} HTTP/1.1\r\n"
    http_request += f"Host: {hostname}\r\n"
    http_request += "User-Agent: Mozilla/5.0\r\n"
    http_request += "Accept: text/html,application/json\r\n"
    http_request += "\r\n"
    return http_request.encode()

def create_http_response(status_code=200, status_phrase="OK", headers=None, body=""):
    """Create HTTP response."""
    if headers is None:
        headers = {}
    
    http_response = f"HTTP/1.1 {status_code} {status_phrase}\r\n"
    for key, value in headers.items():
        http_response += f"{key}: {value}\r\n"
    http_response += "\r\n"
    http_response += body
    return http_response.encode()

def main():
    import os
    script_dir = os.path.dirname(os.path.abspath(__file__))
    pcap_file = os.path.join(script_dir, "http_traffic.pcap")
    
    with open(pcap_file, 'wb') as f:
        # Write PCAP header
        write_pcap_header(f)
        
        # Create HTTP traffic for required hostnames
        hostnames = [
            ("example.com", "192.168.1.10", "10.0.0.1"),
            ("test-site.org", "192.168.1.11", "10.0.0.2"),
            ("demo.example.net", "192.168.1.12", "10.0.0.3"),
            ("secure-app.io", "192.168.1.13", "10.0.0.4"),
            ("api.service.com", "192.168.1.14", "10.0.0.5"),
        ]
        
        timestamp = datetime(2024, 1, 15, 10, 30, 45).timestamp()
        
        for hostname, src_ip, dst_ip in hostnames:
            # HTTP request (missing security headers)
            http_req = create_http_request(hostname, "/api/data")
            packet_req = create_ethernet_ip_tcp_packet(src_ip, dst_ip, 54321, 80, http_req)
            write_packet(f, packet_req, timestamp)
            timestamp += 0.1
            
            # HTTP response without security headers
            http_resp = create_http_response(
                200, "OK",
                {
                    "Content-Type": "application/json",
                    "Set-Cookie": "sessionid=abc123; Path=/"
                },
                '{"data": "test"}'
            )
            packet_resp = create_ethernet_ip_tcp_packet(dst_ip, src_ip, 80, 54321, http_resp)
            write_packet(f, packet_resp, timestamp)
            timestamp += 0.1
            
            # HTTPS request (port 443)
            https_req = create_http_request(hostname, "/secure")
            packet_https_req = create_ethernet_ip_tcp_packet(src_ip, dst_ip, 54322, 443, https_req)
            write_packet(f, packet_https_req, timestamp)
            timestamp += 0.1
            
            # HTTPS response with misconfigured headers
            https_resp = create_http_response(
                200, "OK",
                {
                    "Content-Type": "text/html",
                    "X-Frame-Options": "ALLOWFROM",  # Misconfigured
                    "Strict-Transport-Security": "max-age=1000",  # Too short
                    "Set-Cookie": "token=xyz789; Path=/; SameSite=None"  # Missing Secure
                },
                '<html><body>Test</body></html>'
            )
            packet_https_resp = create_ethernet_ip_tcp_packet(dst_ip, src_ip, 443, 54322, https_resp)
            write_packet(f, packet_https_resp, timestamp)
            timestamp += 0.1

if __name__ == "__main__":
    main()

