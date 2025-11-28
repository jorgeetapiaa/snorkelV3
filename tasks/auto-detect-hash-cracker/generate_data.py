#!/usr/bin/env python3
"""Generate test data for auto-detect-hash-cracker task."""

import hashlib
import bcrypt
import secrets
import json
import base64
from pathlib import Path

def custom_hash(password: bytes) -> bytes:
    """Custom hash: MD5 XOR SHA1(reversed)."""
    md5_hash = hashlib.md5(password).digest()
    reversed_pass = password[::-1]
    sha1_hash = hashlib.sha1(reversed_pass).digest()
    result = bytes(a ^ b for a, b in zip(md5_hash, sha1_hash[:16]))
    return result

data_dir = Path("/app/data")
dicts_dir = data_dir / "dicts"
dicts_dir.mkdir(parents=True, exist_ok=True)

dictionary_words = [
    "password",
    "admin",
    "secret",
    "letmein",
    "welcome",
    "123456",
    "qwerty",
    "dragon",
    "master",
    "hello",
    "monkey",
    "sunshine",
    "football",
    "baseball",
    "shadow",
    "princess",
    "superman",
    "trustno1",
    "batman",
    "thomas",
]

dict1_path = dicts_dir / "common.txt"
dict2_path = dicts_dir / "words.txt"

with open(dict1_path, "w") as f:
    f.write("\n".join(dictionary_words[:10]) + "\n")

with open(dict2_path, "w") as f:
    f.write("\n".join(dictionary_words[10:]) + "\n")

users_data = []
users_data.append(("alice", "md5", "password42"))
users_data.append(("bob", "md5", "secret99"))
users_data.append(("charlie", "md5", "admin01"))
users_data.append(("david", "md5", "letmein88"))
users_data.append(("eve", "sha1", "welcome77"))
users_data.append(("frank", "sha1", "dragon33"))
users_data.append(("grace", "sha1", "master55"))
users_data.append(("henry", "sha1", "hello22"))
users_data.append(("ivan", "mysql", "monkey66"))
users_data.append(("jane", "mysql", "sunshine11"))
users_data.append(("kevin", "mysql", "football44"))
users_data.append(("lisa", "mysql", "baseball00"))

users_data.append(("oliver", "md5_salt_prefix", "password42", "a1b2"))
users_data.append(("patricia", "md5_salt_prefix", "secret99", "c3d4e5f6"))
users_data.append(("quinn", "md5_salt_prefix", "admin01", "1a2b3c4d5e6f"))

users_data.append(("rachel", "sha1_salt_suffix", "welcome77", "9a8b7c"))
users_data.append(("steve", "sha1_salt_suffix", "dragon33", "1f2e3d4c5b"))
users_data.append(("tina", "sha1_salt_suffix", "master55", "a9b8c7d6e5f43"))

users_data.append(("umar", "sha256_salt_sandwich", "monkey66", "f1e2"))
users_data.append(("violet", "sha256_salt_sandwich", "sunshine11", "d3c4b5a6"))
users_data.append(("william", "sha256_salt_sandwich", "football44", "1a2b3c4d5e6f7a8b"))
users_data.append(("mike", "md5", "uncrackable123"))
users_data.append(("nancy", "sha1", "impossible999"))
users_data.append(("oscar", "mysql", "notindict88"))
users_data.append(("xavier", "md5_salt_prefix", "uncrackable123", "salt1234"))
users_data.append(("yara", "sha1_salt_suffix", "impossible999", "salt5678"))
users_data.append(("zoe", "sha512", "password42"))
users_data.append(("adam", "sha512", "secret99"))
users_data.append(("bella", "sha512", "admin01"))
users_data.append(("chris", "bcrypt", "password42", 10))
users_data.append(("diana", "bcrypt", "secret99", 12))
users_data.append(("eric", "bcrypt", "admin01", 14))

users_data.append(("fiona", "scrypt", "welcome77", (16384, 8, 1)))
users_data.append(("george", "scrypt", "dragon33", (16384, 8, 1)))
users_data.append(("helen", "scrypt", "master55", (16384, 8, 1)))
users_data.append(("isaac", "custom", "password42"))
users_data.append(("julia", "custom", "secret99"))
users_data.append(("kyle", "custom", "admin01"))

users_data.append(("dep1", "md5", "letmein88"))
users_data.append(("dep2", "sha1", "welcome77"))

users_data.append(("dependent1", "md5_salt_prefix", "password42", "DEPEND:dep1"))
users_data.append(("dependent2", "sha1_salt_suffix", "secret99", "DEPEND:dep2"))

users_data.append(("obfuscated1", "md5", "letmein88", "json"))
users_data.append(("obfuscated2", "sha1", "welcome77", "xml"))
users_data.append(("obfuscated3", "md5", "admin01", "base64"))

time_timestamp1 = 1698765432
time_timestamp2 = 1698765433
users_data.append(("timeuser1", "md5_salt_prefix", "password42", f"TIMEBASED:{time_timestamp1}"))
users_data.append(("timeuser2", "sha1_salt_suffix", "secret99", f"TIMEBASED:{time_timestamp2}"))

users_data.append(("complex1", "md5", "42ab3"))
users_data.append(("complex2", "sha1", "a42b"))

users_data.append(("mask3digit", "md5", "password123"))
users_data.append(("mask2letter", "sha1", "secretab"))

users_data.append(("leet1", "md5", "p4ssw0rd"))
users_data.append(("case1", "sha1", "PASSWORD"))
users_data.append(("sub1", "md5", "p@ssw0rd"))

corrupted_entries = [
    "baduser1:incomplete",
    "baduser2",
    "baduser3:5d41402abc4b2a76b9719d911017c592:extra",
    "baduser4:nothexchars!!!",
]

users_data.append(("patterngen1", "md5", "test42"))
users_data.append(("patterngen2", "sha1", "abc123"))

additional_words = ["test", "user", "guest", "demo", "sample"]
additional_formats = ["md5", "sha1", "sha512"]
suffixes_3digit = [f"{i:03d}" for i in range(100, 200)]
suffixes_2letter = [f"{c1}{c2}" for c1 in "abc" for c2 in "xyz"]

entry_count = len(users_data)
user_num = 0
for word in additional_words:
    for fmt in additional_formats:
        for suffix in suffixes_3digit[:5]:
            username = f"user{user_num:03d}"
            password = word + suffix
            users_data.append((username, fmt, password))
            entry_count += 1
            user_num += 1
            if entry_count >= 200:
                break
        if entry_count >= 200:
            break
    if entry_count >= 200:
        break
for word in additional_words[:3]:
    for fmt in ["md5", "sha1"]:
        for suffix in suffixes_2letter[:3]:
            username = f"user{user_num:03d}"
            password = word + suffix
            users_data.append((username, fmt, password))
            entry_count += 1
            user_num += 1
            if entry_count >= 220:  # Stop at 220 entries
                break
        if entry_count >= 220:
            break
    if entry_count >= 220:
        break

# First pass: Generate all non-dependent hashes and store them
hash_cache = {}  # username -> (hash_value, password)

# Generate users.txt
users_path = data_dir / "users.txt"

# First, generate all non-dependent entries
with open(users_path, "w") as f:
    for entry in users_data:
        if len(entry) == 3:
            username, hash_type, password = entry
            salt_or_cost = None
            obfuscation = None
        elif len(entry) == 4:
            username, hash_type, password, salt_or_cost = entry
            obfuscation = None
        else:
            continue
        
        if isinstance(salt_or_cost, str) and salt_or_cost.startswith("DEPEND:"):
            continue
        
        if hash_type == "md5":
            hash_value = hashlib.md5(password.encode()).hexdigest()
        elif hash_type == "sha1":
            hash_value = hashlib.sha1(password.encode()).hexdigest()
        elif hash_type == "sha512":
            hash_value = hashlib.sha512(password.encode()).hexdigest()
        elif hash_type == "mysql":
            # MySQL 4.1 double-SHA1: SHA1(SHA1(password))
            first_hash = hashlib.sha1(password.encode()).digest()
            double_hash = hashlib.sha1(first_hash).hexdigest()
            hash_value = f"*{double_hash}"
        elif hash_type == "md5_salt_prefix":
            if isinstance(salt_or_cost, str) and salt_or_cost.startswith("TIMEBASED:"):
                timestamp = int(salt_or_cost.split(":")[1])
                time_hex = hex(timestamp)[2:]
                time_salt = time_hex[:8].zfill(8)
                if timestamp % 2 == 0:
                    time_salt = time_salt[::-1]
                salt_or_cost = time_salt
                salted_password = salt_or_cost + password
                md5_hash = hashlib.md5(salted_password.encode()).hexdigest()
                hash_value = f"TIMEBASED:{timestamp}:{salt_or_cost}{md5_hash}"
            else:
                salted_password = salt_or_cost + password
                hash_value = hashlib.md5(salted_password.encode()).hexdigest()
                hash_value = salt_or_cost + hash_value
        elif hash_type == "sha1_salt_suffix":
            if isinstance(salt_or_cost, str) and salt_or_cost.startswith("TIMEBASED:"):
                timestamp = int(salt_or_cost.split(":")[1])
                time_hex = hex(timestamp)[2:]
                time_salt = time_hex[:8].zfill(8)
                if timestamp % 2 == 0:
                    time_salt = time_salt[::-1]
                salt_or_cost = time_salt
                salted_password = password + salt_or_cost
                sha1_hash = hashlib.sha1(salted_password.encode()).hexdigest()
                hash_value = f"TIMEBASED:{timestamp}:{sha1_hash}{salt_or_cost}"
            else:
                salted_password = password + salt_or_cost
                hash_value = hashlib.sha1(salted_password.encode()).hexdigest()
                hash_value = hash_value + salt_or_cost
        elif hash_type == "sha256_salt_sandwich":
            salted_password = salt_or_cost + password + salt_or_cost
            hash_value = hashlib.sha256(salted_password.encode()).hexdigest()
            hash_value = salt_or_cost + hash_value + salt_or_cost
        elif hash_type == "bcrypt":
            cost = salt_or_cost
            salt = bcrypt.gensalt(rounds=cost, prefix=b'2a')
            hash_value = bcrypt.hashpw(password.encode(), salt).decode('ascii')
        elif hash_type == "scrypt":
            N, r, p = salt_or_cost
            salt_bytes = secrets.token_bytes(16)
            salt_hex = salt_bytes.hex()
            hash_bytes = hashlib.scrypt(
                password.encode(),
                salt=salt_bytes,
                n=N,
                r=r,
                p=p,
                dklen=32
            )
            hash_hex = hash_bytes.hex()
            hash_value = f"scrypt:{N}:{r}:{p}:{salt_hex}:{hash_hex}"
        elif hash_type == "custom":
            custom_hash_bytes = custom_hash(password.encode())
            hash_value = f"CUSTOM:{custom_hash_bytes.hex()}"
        else:
            continue
        
        if salt_or_cost in ("json", "xml", "base64"):
            obfuscation = salt_or_cost
            salt_or_cost = None
        
        if obfuscation == "json":
            hash_value = json.dumps({"hash": hash_value})
        elif obfuscation == "xml":
            hash_value = f"<hash>{hash_value}</hash>"
        elif obfuscation == "base64":
            hash_value = base64.b64encode(hash_value.encode()).decode('ascii')
        
        hash_cache[username] = (hash_value, password)
        
        f.write(f"{username}:{hash_value}\n")
    
    for entry in users_data:
        if len(entry) == 4:
            username, hash_type, password, salt_or_cost = entry
        else:
            continue
        
        # Only process dependent entries
        if not (isinstance(salt_or_cost, str) and salt_or_cost.startswith("DEPEND:")):
            continue
        
        dep_username = salt_or_cost.split(":", 1)[1]
        if dep_username not in hash_cache:
            continue
        
        _, dep_password = hash_cache[dep_username]
        if hash_type == "md5_salt_prefix":
            salted_password = dep_password + password
            hash_value = hashlib.md5(salted_password.encode()).hexdigest()
            hash_value = f"DEPEND:{dep_username}:{hash_value}"
        elif hash_type == "sha1_salt_suffix":
            salted_password = password + dep_password
            hash_value = hashlib.sha1(salted_password.encode()).hexdigest()
            hash_value = f"DEPEND:{dep_username}:{hash_value}"
        else:
            continue
        
        f.write(f"{username}:{hash_value}\n")
    
    for corrupted_line in corrupted_entries:
        f.write(f"{corrupted_line}\n")

