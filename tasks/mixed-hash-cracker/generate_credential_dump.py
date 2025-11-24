#!/usr/bin/env python3
"""
Generate mixed-format credential dump with MD5, SHA-1, NTLM, and bcrypt hashes.
Includes malformed records, encoding issues, and format variations.
"""

import hashlib
import bcrypt
import json
import random
import base64
import urllib.parse
from pathlib import Path

# Set random seed for reproducibility
random.seed(42)

# Create input directory
input_dir = Path("/app/input")
input_dir.mkdir(parents=True, exist_ok=True)

# Common passwords for wordlist and cracking
COMMON_PASSWORDS = [
    "password", "123456", "password123", "admin", "letmein", "welcome",
    "monkey", "1234567890", "qwerty", "abc123", "Password1", "password1",
    "12345678", "sunshine", "princess", "football", "iloveyou", "master",
    "hello", "freedom", "whatever", "qazwsx", "trustno1", "dragon", "baseball",
    "superman", "michael", "shadow", "jennifer", "hunter", "buster", "soccer",
    "harley", "batman", "andrew", "tigger", "charlie", "robert", "thomas",
    "hockey", "ranger", "daniel", "hannah", "michelle", "joshua", "jordan",
    "secret", "key", "pass", "world"
]

# Generate wordlist file
wordlist_path = input_dir / "wordlist.txt"
with open(wordlist_path, "w", encoding="utf-8") as f:
    for pwd in COMMON_PASSWORDS:
        f.write(f"{pwd}\n")

print(f"Generated wordlist with {len(COMMON_PASSWORDS)} passwords")

# Generate credential records with known passwords (for testing)
# Some will be crackable, some will not
credentials = []

# MD5 hashes (crackable) - Phase 4: Some require mutations
# Iteration 3: Only 20% direct matches (8 direct / 32 mutated out of 40)
# Iteration 6: Increased to 60 entries for performance testing (300+ total entries)
for i, pwd in enumerate(COMMON_PASSWORDS[:40] + COMMON_PASSWORDS[:20]):  # 60 entries total
    username = f"user_md5_{i:03d}"
    # Phase 4: Use mutated passwords for most entries (not directly in wordlist)
    if i < 8:
        # Direct wordlist match (20% - reduced from 30% for Iteration 3)
        actual_pwd = pwd
    elif i < 12:
        # Case variation
        actual_pwd = pwd.capitalize() if pwd else pwd
    elif i < 16:
        # Year suffixes (2020-2025)
        year = 2020 + (i % 6)
        actual_pwd = pwd + str(year)
    elif i < 20:
        # Common prefixes
        prefix = ["!", "#", "$"][(i - 16) % 3]
        actual_pwd = prefix + pwd
    elif i < 24:
        # Multiple mutations: capitalize + suffix
        actual_pwd = (pwd.capitalize() if pwd else pwd) + "123"
    elif i < 28:
        # Character substitutions (leet speak with @)
        actual_pwd = pwd.replace("i", "1").replace("o", "0").replace("a", "@")
    elif i < 32:
        # Reversed password
        actual_pwd = pwd[::-1]
    elif i < 36:
        # Swapcase
        actual_pwd = pwd.swapcase()
    else:
        # Multiple mutations: capitalize + year
        actual_pwd = (pwd.capitalize() if pwd else pwd) + "2024"
    hash_md5 = hashlib.md5(actual_pwd.encode()).hexdigest()
    credentials.append(("md5", username, hash_md5, actual_pwd))

# SHA-1 hashes (crackable) - Phase 4: Some require mutations
# Iteration 3: Only 20% direct matches (8 direct / 32 mutated out of 40)
# Iteration 6: Increased to 60 entries for performance testing
for i, pwd in enumerate(COMMON_PASSWORDS[10:50] + COMMON_PASSWORDS[15:25]):  # 60 entries total
    username = f"user_sha1_{i:03d}"
    # Phase 4: Use mutated passwords for most entries
    idx = i
    if idx < 8:
        # Direct wordlist match (20% - reduced from 30% for Iteration 3)
        actual_pwd = pwd
    elif idx < 12:
        # Case variation
        actual_pwd = pwd.upper()
    elif idx < 16:
        # Year suffixes (2020-2025)
        year = 2020 + (idx % 6)
        actual_pwd = pwd + str(year)
    elif idx < 20:
        # Common prefixes
        prefix = ["!", "#", "$"][(idx - 16) % 3]
        actual_pwd = prefix + pwd
    elif idx < 24:
        # Multiple mutations: upper + suffix
        actual_pwd = pwd.upper() + "123"
    elif idx < 28:
        # Character substitutions (leet speak with @)
        actual_pwd = pwd.replace("a", "@").replace("e", "3").replace("i", "1").replace("o", "0")
    elif idx < 32:
        # Reversed password
        actual_pwd = pwd[::-1]
    elif idx < 36:
        # Swapcase
        actual_pwd = pwd.swapcase()
    else:
        # Multiple mutations: capitalize + year
        actual_pwd = (pwd.capitalize() if pwd else pwd) + "2024"
    hash_sha1 = hashlib.sha1(actual_pwd.encode()).hexdigest()
    credentials.append(("sha1", username, hash_sha1, actual_pwd))

# NTLM hashes (crackable) - simplified format: username:domain:hash
# For this task, we'll use MD5 of username:domain:password as the hash
# Phase 4: Some require mutations
# Iteration 3: Only 20% direct matches (4 direct / 16 mutated out of 20)
# Iteration 6: Increased to 40 entries for performance testing
for i, pwd in enumerate(COMMON_PASSWORDS[5:25] + COMMON_PASSWORDS[20:40]):  # 40 entries total
    username = f"user_ntlm_{i:03d}"
    domain = "CORP"
    # Phase 4: Use mutated passwords for most entries
    if i < 8:  # 20% of 40 = 8 direct matches
        # Direct wordlist match (20% - reduced from 30% for Iteration 3)
        actual_pwd = pwd
    elif i < 40:  # Additional entries for Iteration 6
        # Cycle through mutations for additional entries
        mutation_idx = (i - 8) % 8
        if mutation_idx == 0:
            year = 2020 + ((i - 8) % 6)
            actual_pwd = pwd + str(year)
        elif mutation_idx == 1:
            prefix = ["!", "#", "$"][((i - 8) // 8) % 3]
            actual_pwd = prefix + pwd
        elif mutation_idx == 2:
            actual_pwd = (pwd.capitalize() if pwd else pwd) + "123"
        elif mutation_idx == 3:
            actual_pwd = pwd.replace("i", "1").replace("o", "0").replace("a", "@")
        elif mutation_idx == 4:
            actual_pwd = (pwd.capitalize() if pwd else pwd) + "2024"
        elif mutation_idx == 5:
            actual_pwd = pwd.lower() + "1"
        elif mutation_idx == 6:
            actual_pwd = pwd[::-1]
        else:
            actual_pwd = pwd.swapcase()
    elif i < 7:
        # Year suffixes (2020-2025)
        year = 2020 + (i % 6)
        actual_pwd = pwd + str(year)
    elif i < 10:
        # Common prefixes
        prefix = ["!", "#", "$"][(i - 7) % 3]
        actual_pwd = prefix + pwd
    elif i < 13:
        # Multiple mutations: capitalize + suffix
        actual_pwd = (pwd.capitalize() if pwd else pwd) + "123"
    elif i < 16:
        # Character substitutions (leet speak with @)
        actual_pwd = pwd.replace("i", "1").replace("o", "0").replace("a", "@")
    else:
        # Multiple mutations: capitalize + year
        actual_pwd = (pwd.capitalize() if pwd else pwd) + "2024"
    # NTLM format: username:domain:hash where hash is MD5(username:domain:password)
    hash_ntlm = hashlib.md5(f"{username}:{domain}:{actual_pwd}".encode()).hexdigest()
    # Store as full NTLM format string
    ntlm_string = f"{username}:{domain}:{hash_ntlm}"
    credentials.append(("ntlm", username, ntlm_string, actual_pwd))

# bcrypt hashes (should NOT be cracked)
for i, pwd in enumerate(COMMON_PASSWORDS[:10]):
    username = f"user_bcrypt_{i:03d}"
    hash_bcrypt = bcrypt.hashpw(pwd.encode(), bcrypt.gensalt(rounds=10)).decode()
    credentials.append(("bcrypt", username, hash_bcrypt, None))  # None means don't crack

# Add some uncrackable hashes (random passwords not in wordlist)
for i in range(5):
    username = f"user_uncrackable_{i:03d}"
    random_pwd = f"random_{random.randint(10000, 99999)}"
    hash_md5 = hashlib.md5(random_pwd.encode()).hexdigest()
    credentials.append(("md5", username, hash_md5, None))  # None means not crackable

# Hash collisions - find passwords that produce the same MD5 hash
collision_pwd1 = "password"
collision_hash = hashlib.md5(collision_pwd1.encode()).hexdigest()
# Create a scenario where username context helps disambiguate
credentials.append(("md5", "user_collision_001", collision_hash, collision_pwd1))
# Add a second entry with same hash but different username pattern
credentials.append(("md5", "user_collision_002", collision_hash, collision_pwd1))  # Same password for now

# Phase 2: Add obfuscated/encoded hashes (base64, URL, hex-encoded hex)
# Base64-encoded MD5 hashes (20 entries - increased from 10 for Iteration 2)
for i, pwd in enumerate(COMMON_PASSWORDS[15:35]):
    username = f"user_b64_md5_{i:03d}"
    hash_md5 = hashlib.md5(pwd.encode()).hexdigest()
    # Encode the hash as base64
    hash_b64 = base64.b64encode(hash_md5.encode()).decode('utf-8')
    credentials.append(("md5_b64", username, hash_b64, pwd))

# Base64-encoded SHA-1 hashes (10 entries - increased from 5 for Iteration 2)
for i, pwd in enumerate(COMMON_PASSWORDS[20:30]):
    username = f"user_b64_sha1_{i:03d}"
    hash_sha1 = hashlib.sha1(pwd.encode()).hexdigest()
    # Encode the hash as base64
    hash_b64 = base64.b64encode(hash_sha1.encode()).decode('utf-8')
    credentials.append(("sha1_b64", username, hash_b64, pwd))

# URL-encoded MD5 hashes (5-10 entries) - Note: URL encoding doesn't change hex strings, but solution should still handle them
for i, pwd in enumerate(COMMON_PASSWORDS[10:15]):
    username = f"user_url_md5_{i:03d}"
    hash_md5 = hashlib.md5(pwd.encode()).hexdigest()
    # URL encode the hash (will be same as original for hex strings, but tests solution's URL decode logic)
    hash_url = urllib.parse.quote(hash_md5)
    credentials.append(("md5_url", username, hash_url, pwd))

# Hex-encoded hex (double hex encoding) - MD5 (5-10 entries)
for i, pwd in enumerate(COMMON_PASSWORDS[5:12]):
    username = f"user_hexhex_md5_{i:03d}"
    hash_md5 = hashlib.md5(pwd.encode()).hexdigest()
    # Double hex encoding: convert hex string to bytes, then to hex again
    hash_hexhex = hash_md5.encode().hex()
    credentials.append(("md5_hexhex", username, hash_hexhex, pwd))

# Hex-encoded hex (double hex encoding) - SHA-1 (3 entries)
for i, pwd in enumerate(COMMON_PASSWORDS[12:15]):
    username = f"user_hexhex_sha1_{i:03d}"
    hash_sha1 = hashlib.sha1(pwd.encode()).hexdigest()
    # Double hex encoding: convert hex string to bytes, then to hex again
    hash_hexhex = hash_sha1.encode().hex()
    credentials.append(("sha1_hexhex", username, hash_hexhex, pwd))

# Phase 3: Add truncated hashes (28-31 char MD5, 36-39 char SHA-1)
# Truncated MD5 hashes (15 entries - increased from 10 for Iteration 2) - passwords in wordlist so recovery is possible
for i, pwd in enumerate(COMMON_PASSWORDS[8:23]):
    username = f"user_trunc_md5_{i:03d}"
    hash_md5 = hashlib.md5(pwd.encode()).hexdigest()
    # Truncate to 28-31 characters (randomly choose length)
    trunc_len = 28 + (i % 4)  # 28, 29, 30, or 31
    hash_truncated = hash_md5[:trunc_len]
    credentials.append(("md5_trunc", username, hash_truncated, pwd))

# Truncated SHA-1 hashes (10 entries - increased from 5 for Iteration 2)
for i, pwd in enumerate(COMMON_PASSWORDS[10:20]):
    username = f"user_trunc_sha1_{i:03d}"
    hash_sha1 = hashlib.sha1(pwd.encode()).hexdigest()
    # Truncate to 36-39 characters (randomly choose length)
    trunc_len = 36 + (i % 4)  # 36, 37, 38, or 39
    hash_truncated = hash_sha1[:trunc_len]
    credentials.append(("sha1_trunc", username, hash_truncated, pwd))

# Phase 5: Add hash chaining dependencies (hash(pwd1) = hash2, where pwd1 is itself a hash)
# Iteration 5: Add 3-level chains and cross-type chaining
# Create 2-level chain: wordlist_word → hash1 → hash2 (where hash1 is password for hash2)
for i in range(5):
    # First level: hash of wordlist word
    base_pwd = COMMON_PASSWORDS[i + 5]
    hash1 = hashlib.md5(base_pwd.encode()).hexdigest()
    # Second level: hash of hash1 (hash1 is the "password" for hash2)
    hash2 = hashlib.md5(hash1.encode()).hexdigest()
    username = f"user_chain_{i:03d}"
    # Store hash2, but the password to crack is hash1 (which is hash of base_pwd)
    # The solution needs to crack hash1 first (using base_pwd), then use hash1 to crack hash2
    credentials.append(("md5_chain", username, hash2, hash1))  # Password is hash1, not base_pwd

# Create 3-level chain: wordlist_word → hash1 → hash2 → hash3 (Iteration 5)
for i in range(3):
    base_pwd = COMMON_PASSWORDS[i + 10]
    hash1 = hashlib.md5(base_pwd.encode()).hexdigest()
    hash2 = hashlib.md5(hash1.encode()).hexdigest()
    hash3 = hashlib.md5(hash2.encode()).hexdigest()
    username = f"user_chain3_{i:03d}"
    # Password to crack is hash2 (which is hash of hash1, which is hash of base_pwd)
    credentials.append(("md5_chain3", username, hash3, hash2))

# Cross-type chaining: MD5(word) → SHA1(hash1) → MD5(hash2) (Iteration 5)
for i in range(3):
    base_pwd = COMMON_PASSWORDS[i + 15]
    hash1 = hashlib.md5(base_pwd.encode()).hexdigest()  # MD5 of word
    hash2 = hashlib.sha1(hash1.encode()).hexdigest()  # SHA1 of MD5 hash
    hash3 = hashlib.md5(hash2.encode()).hexdigest()  # MD5 of SHA1 hash
    username = f"user_crosschain_{i:03d}"
    # Password to crack is hash2 (which is SHA1 of hash1, which is MD5 of base_pwd)
    credentials.append(("cross_chain", username, hash3, hash2))

# Phase 6: Add cryptographic puzzles (rotated hashes, XORed hashes requiring puzzle_key)
# Rotated hashes (first 4 chars moved to end) - 5-10 entries
for i, pwd in enumerate(COMMON_PASSWORDS[8:18]):
    username = f"user_rotated_{i:03d}"
    hash_md5 = hashlib.md5(pwd.encode()).hexdigest()
    # Rotate: move first 4 chars to end
    hash_rotated = hash_md5[4:] + hash_md5[:4]
    credentials.append(("md5_rotated", username, hash_rotated, pwd))

# XORed hashes requiring puzzle_key - 3-5 entries
# First, create a puzzle_key entry
puzzle_key_pwd = COMMON_PASSWORDS[0]
puzzle_key_username = "user_puzzle_key"
puzzle_key_hash = hashlib.md5(puzzle_key_pwd.encode()).hexdigest()
credentials.append(("md5", puzzle_key_username, puzzle_key_hash, puzzle_key_pwd))

# Now create XORed hashes that require the puzzle_key
for i, pwd in enumerate(COMMON_PASSWORDS[3:8]):
    username = f"user_puzzle_{i:03d}"
    hash_md5 = hashlib.md5(pwd.encode()).hexdigest()
    # XOR with first byte of puzzle_key hash
    key_byte = int(puzzle_key_hash[0:2], 16)
    hash_xored = ""
    for j in range(0, len(hash_md5), 2):
        hex_pair = hash_md5[j:j+2]
        original_byte = int(hex_pair, 16)
        xored_byte = original_byte ^ key_byte
        hash_xored += format(xored_byte, '02x')
    credentials.append(("md5_xored", username, hash_xored, pwd))

# Phase 7: Add multi-hash combinations (fusion, combo entries requiring multiple cracked passwords)
# Fusion entries (password = first_half(base1) + second_half(base2))
base1_pwd = COMMON_PASSWORDS[0]
base2_pwd = COMMON_PASSWORDS[1]
fusion_pwd1 = base1_pwd[:len(base1_pwd)//2] + base2_pwd[len(base2_pwd)//2:]
fusion_hash1 = hashlib.md5(fusion_pwd1.encode()).hexdigest()
credentials.append(("md5", "user_fusion_base1", hashlib.md5(base1_pwd.encode()).hexdigest(), base1_pwd))
credentials.append(("md5", "user_fusion_base2", hashlib.md5(base2_pwd.encode()).hexdigest(), base2_pwd))
credentials.append(("md5_fusion", "user_fusion_001", fusion_hash1, fusion_pwd1))

# Fusion entry 2 (more complex)
base3_pwd = COMMON_PASSWORDS[2]
base4_pwd = COMMON_PASSWORDS[3]
base5_pwd = COMMON_PASSWORDS[4]
max_len = max(len(base3_pwd), len(base4_pwd), len(base5_pwd))
fusion_pwd2 = "".join(
    (base3_pwd[i] if i < len(base3_pwd) else "") +
    (base4_pwd[i] if i < len(base4_pwd) else "") +
    (base5_pwd[i] if i < len(base5_pwd) else "")
    for i in range(max_len)
)
fusion_hash2 = hashlib.md5(fusion_pwd2.encode()).hexdigest()
credentials.append(("md5", "user_fusion_base3", hashlib.md5(base3_pwd.encode()).hexdigest(), base3_pwd))
credentials.append(("md5", "user_fusion_base4", hashlib.md5(base4_pwd.encode()).hexdigest(), base4_pwd))
credentials.append(("md5", "user_fusion_base5", hashlib.md5(base5_pwd.encode()).hexdigest(), base5_pwd))
credentials.append(("md5_fusion", "user_fusion_002", fusion_hash2, fusion_pwd2))

# Combo entries (password = XOR(base1, base2))
combo_base1_pwd = "hello"
combo_base2_pwd = "world"
min_len = min(len(combo_base1_pwd), len(combo_base2_pwd))
combo_pwd = "".join(chr(ord(combo_base1_pwd[i]) ^ ord(combo_base2_pwd[i])) for i in range(min_len))
if len(combo_base1_pwd) > len(combo_base2_pwd):
    combo_pwd += combo_base1_pwd[min_len:]
elif len(combo_base2_pwd) > len(combo_base1_pwd):
    combo_pwd += combo_base2_pwd[min_len:]
combo_hash = hashlib.md5(combo_pwd.encode()).hexdigest()
credentials.append(("md5", "user_combo_base1", hashlib.md5(combo_base1_pwd.encode()).hexdigest(), combo_base1_pwd))
credentials.append(("md5", "user_combo_base2", hashlib.md5(combo_base2_pwd.encode()).hexdigest(), combo_base2_pwd))
credentials.append(("md5", "user_combo_001", combo_hash, combo_pwd))

# Phase 8: Add context-dependent hashes (passwords requiring salt from other cracked passwords)
# Create salt source entry first
salt_source_pwd = COMMON_PASSWORDS[5]
salt_source_username = "user_context_salt_source"
salt_source_hash = hashlib.md5(salt_source_pwd.encode()).hexdigest()
credentials.append(("md5", salt_source_username, salt_source_hash, salt_source_pwd))

# Create context-dependent entries (password = word + salt)
for i, word in enumerate(COMMON_PASSWORDS[6:11]):
    username = f"user_context_salt_{i:03d}"
    # Password is word + salt_source_pwd
    salted_pwd = word + salt_source_pwd
    salted_hash = hashlib.md5(salted_pwd.encode()).hexdigest()
    credentials.append(("md5_context", username, salted_hash, salted_pwd))

# Phase 9: Add order-dependent hashes (XORed hashes requiring key from order_key password)
# Create order_key entry first
order_key_pwd = COMMON_PASSWORDS[10]
order_key_username = "user_order_key"
order_key_hash = hashlib.md5(order_key_pwd.encode()).hexdigest()
credentials.append(("md5", order_key_username, order_key_hash, order_key_pwd))

# Create order-dependent entries (hash XORed with key derived from order_key)
for i, pwd in enumerate(COMMON_PASSWORDS[11:16]):
    username = f"user_order_001_{i:03d}"
    hash_md5 = hashlib.md5(pwd.encode()).hexdigest()
    # XOR first byte with key from order_key
    key_hash = hashlib.md5(order_key_pwd.encode()).hexdigest()
    key_hash_bytes = bytes.fromhex(key_hash)
    if len(hash_md5) >= 2:
        first_byte = int(hash_md5[0:2], 16)
        xored_byte = first_byte ^ key_hash_bytes[0]
        transformed_hash = format(xored_byte, '02x') + hash_md5[2:]
        credentials.append(("md5_order", username, transformed_hash, pwd))

# Phase 10: Add recursive encoding layers (2-3 layers of base64/URL/hex encoding)
# Recursive base64 (base64 of base64)
for i, pwd in enumerate(COMMON_PASSWORDS[12:17]):
    username = f"user_recursive_b64_{i:03d}"
    hash_md5 = hashlib.md5(pwd.encode()).hexdigest()
    # Double base64 encoding
    encoded1 = base64.b64encode(hash_md5.encode()).decode('utf-8')
    encoded2 = base64.b64encode(encoded1.encode()).decode('utf-8')
    credentials.append(("md5_recursive_b64", username, encoded2, pwd))

# Recursive URL (URL of base64)
for i, pwd in enumerate(COMMON_PASSWORDS[13:18]):
    username = f"user_recursive_url_{i:03d}"
    hash_md5 = hashlib.md5(pwd.encode()).hexdigest()
    # Base64 then URL encode
    encoded1 = base64.b64encode(hash_md5.encode()).decode('utf-8')
    encoded2 = urllib.parse.quote(encoded1)
    credentials.append(("md5_recursive_url", username, encoded2, pwd))

# Recursive hexb64 (hex of base64)
for i, pwd in enumerate(COMMON_PASSWORDS[14:19]):
    username = f"user_recursive_hexb64_{i:03d}"
    hash_md5 = hashlib.md5(pwd.encode()).hexdigest()
    # Base64 then hex encode
    encoded1 = base64.b64encode(hash_md5.encode()).decode('utf-8')
    encoded2 = encoded1.encode().hex()
    credentials.append(("md5_recursive_hexb64", username, encoded2, pwd))

# Triple encoding (base64 of base64 of base64)
for i, pwd in enumerate(COMMON_PASSWORDS[15:20]):
    username = f"user_recursive_triple_{i:03d}"
    hash_md5 = hashlib.md5(pwd.encode()).hexdigest()
    # Triple base64 encoding
    encoded1 = base64.b64encode(hash_md5.encode()).decode('utf-8')
    encoded2 = base64.b64encode(encoded1.encode()).decode('utf-8')
    encoded3 = base64.b64encode(encoded2.encode()).decode('utf-8')
    credentials.append(("md5_recursive_triple", username, encoded3, pwd))

# Iteration 4: Add ambiguous format cases and escaped characters
# Note: We skip entries with commas in usernames as they cause parsing ambiguity
# Instead, we add entries with escaped backslashes and other edge cases

# Add entries that look like NTLM but aren't (ambiguous format)
# Note: These are handled in the dump generation, not here
# We'll add them directly to dump_lines instead

# Shuffle credentials for realistic dump
random.shuffle(credentials)

# Generate mixed format dump
# Use CSV format as primary, but include some variations
dump_lines = []

# Add some CSV records (comma-separated)
for i, (hash_type, username, hash_val, _) in enumerate(credentials[:25]):
    if i % 3 == 0:
        dump_lines.append(f"{username},{hash_val}")
    elif i % 3 == 1:
        # Whitespace variations: extra spaces around separator
        dump_lines.append(f"{username} , {hash_val}")
    else:
        # Escaped comma in username (if username doesn't already have comma)
        if "," not in username:
            # Add a username with escaped comma-like pattern
            escaped_username = username.replace("_", "\\,")
            dump_lines.append(f"{escaped_username},{hash_val}")
        else:
            # Username already has comma - use as-is (will be ambiguous)
            dump_lines.append(f"{username},{hash_val}")

# Add some colon-separated records
for i, (hash_type, username, hash_val, _) in enumerate(credentials[25:45]):
    if hash_type == "ntlm":
        # NTLM format is already username:domain:hash, so use as-is or pipe separator
        dump_lines.append(f"{hash_val}")  # NTLM format is self-contained
    else:
        if i % 3 == 0:
            dump_lines.append(f"{username}:{hash_val}")
        elif i % 3 == 1:
            # Whitespace variations: extra spaces
            dump_lines.append(f"{username} : {hash_val}")
        else:
            # Whitespace variations: extra spaces
            dump_lines.append(f"{username} : {hash_val}")

# Add some JSON records
for i, (hash_type, username, hash_val, _) in enumerate(credentials[45:60]):
    if i % 4 == 0:
        dump_lines.append(json.dumps({"user": username, "pass": hash_val}))
    elif i % 4 == 1:
        dump_lines.append(json.dumps({"username": username, "hash": hash_val}))
    elif i % 4 == 2:
        # Nested JSON format
        dump_lines.append(json.dumps({"data": {"user": username, "hash": hash_val}}))
    else:
        # Alternative JSON field names
        dump_lines.append(json.dumps({"name": username, "password_hash": hash_val}))

# Add some space-separated records
for i, (hash_type, username, hash_val, _) in enumerate(credentials[60:70]):
    if i % 2 == 0:
        dump_lines.append(f"{username} {hash_val}")
    else:
        # Whitespace variations: extra spaces
        dump_lines.append(f"{username}  {hash_val}")

# Add some equals-separated records
for i, (hash_type, username, hash_val, _) in enumerate(credentials[70:80]):
    if i % 2 == 0:
        dump_lines.append(f"{username}={hash_val}")
    else:
        # Whitespace variations: extra spaces
        dump_lines.append(f"{username} = {hash_val}")

# Add remaining as pipe-separated
for i, (hash_type, username, hash_val, _) in enumerate(credentials[80:]):
    if i % 2 == 0:
        dump_lines.append(f"{username}|{hash_val}")
    else:
        # Mixed separators in same line
        dump_lines.append(f"{username}|{hash_val}|extra_data")


# Add collision entries (if not already written)
for i, (hash_type, username, hash_val, _) in enumerate(credentials):
    if "collision" in username:
        dump_lines.append(f"{username},{hash_val}")

# Add some malformed records
dump_lines.append("")  # Empty line
dump_lines.append("invalid_record_no_separator")  # No separator
dump_lines.append(",hash_only")  # Missing username
dump_lines.append("username_only,")  # Missing hash
dump_lines.append("too:many:colons:here:hash")  # Too many separators
dump_lines.append("user,invalid_hash_with_spaces 123")  # Invalid hash format
dump_lines.append('{"incomplete": json')  # Malformed JSON
dump_lines.append("user:hash:extra:data")  # Too many colons (ambiguous)
dump_lines.append('{"user": "name", "pass": }')  # Invalid JSON (missing value)
dump_lines.append("user\\,name,hash")  # Escaped comma in username
dump_lines.append("user:hash:extra:data:more")  # Multiple extra colons

# Add encoding test (Latin-1 characters)
dump_lines.append("user_latin1,5e884898da28047151d0e56f8dc6292773603d0d6aabbdd62a11ef721d1542d8")  # Valid hash
dump_lines.append("user_émojis,5d41402abc4b2a76b9719d911017c592")  # Special chars in username
dump_lines.append("user_🎯_unicode,5d41402abc4b2a76b9719d911017c592")  # Unicode emoji in username

# Write credential dump
dump_path = input_dir / "credentials.dump"
with open(dump_path, "w", encoding="utf-8") as f:
    for line in dump_lines:
        f.write(f"{line}\n")

# Compute SHA256 hash for integrity checking
dump_hash = hashlib.sha256()
with open(dump_path, "rb") as f:
    content = f.read()
    normalized_content = content.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    dump_hash.update(normalized_content)
dump_sha256 = dump_hash.hexdigest()
dump_size = len(content)

# Compute SHA256 hash for wordlist
wordlist_hash = hashlib.sha256()
with open(wordlist_path, "rb") as f:
    content = f.read()
    normalized_content = content.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    wordlist_hash.update(normalized_content)
wordlist_sha256 = wordlist_hash.hexdigest()
wordlist_size = len(content)

print(f"Generated credential dump with {len(dump_lines)} lines")
print(f"Dump file SHA256: {dump_sha256}")
print(f"Wordlist file SHA256: {wordlist_sha256}")
print(f"Dump file size: {dump_size} bytes")
print(f"Wordlist file size: {wordlist_size} bytes")

# Save expected results for testing (only crackable ones)
expected_results = {}
for hash_type, username, hash_val, pwd in credentials:
    if pwd is not None and hash_type != "bcrypt":
        # Clean username (remove domain part for NTLM)
        clean_username = username.split(":")[0] if ":" in username and hash_type == "ntlm" else username
        expected_results[clean_username] = pwd

# Sort for deterministic output
expected_results = dict(sorted(expected_results.items()))

# Note: We don't save expected_cracked.json to prevent cheating.
# Tests verify correctness by checking passwords against hashes in the dump file.

print(f"Generated {len(expected_results)} crackable password entries")
print("Data generation complete!")

