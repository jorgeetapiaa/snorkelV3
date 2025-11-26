#!/usr/bin/env python3
def demonstrate_vulnerability():
    print("DNS Cache Poisoning Attack Demonstration:")
    print("==========================================")
    
    print("\nStep 1: Normal DNS resolution process:")
    print("Client: 'What is the IP for example.com?'\nDNS Server: 'I don't know, let me ask the authoritative server'\nAuthoritative Server: 'example.com is at 93.184.216.34'\nDNS Server: Caches this response\nClient: Receives correct IP 93.184.216.34")
    
    print("\nStep 2: Attack scenario:")
    print("Attacker: 'I'll send a fake response before the real one arrives'\nAttacker: 'example.com is at 192.168.1.100' (malicious IP)\nDNS Server: Caches the malicious IP (if it arrives first)\nClient: Receives poisoned IP 192.168.1.100 instead of real IP")
    
    print("\nStep 3: Why this works on vulnerable server:")
    print("- Recursion enabled for all clients\n- No source validation (IP spoofing possible)\n- No DNS transaction ID randomness verification\n- No rate limiting on responses")

def demonstrate_mitigation():
    print("\nMitigation Techniques:")
    print("======================")
    
    print("\n1. Access Controls:")
    print("   - Restrict recursion to trusted networks only\n   - Apply ACLs to limit who can query recursively")
    
    print("\n2. DNSSEC:")
    print("   - Provides authentication of DNS responses\n   - Ensures response integrity and authenticity\n   - Prevents acceptance of forged responses")
    
    print("\n3. Randomization and Rate Limiting:")
    print("   - Use cryptographically strong transaction IDs\n   - Add random source ports to queries\n   - Implement response rate limiting")

def show_before_after_configs():
    print("\nConfiguration Changes:")
    print("======================")
    print("BEFORE (Vulnerable):\n  - recursion yes;\n  - allow-recursion { any; };\n  - dnssec-validation no;\n  - No rate limiting")
    
    print("\nAFTER (Secure):\n  - recursion yes; (for trusted clients only)\n  - allow-recursion { trusted_networks; };\n  - dnssec-validation auto;\n  - rate-limiting enabled")

if __name__ == "__main__":
    demonstrate_vulnerability()
    demonstrate_mitigation()
    show_before_after_configs()
