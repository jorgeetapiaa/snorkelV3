#!/usr/bin/env python3
"""
Generate SQLite database with mixed password hash formats and policy hint files.
"""

import sqlite3
import hashlib
import json
import os
from passlib.hash import apr_md5_crypt, phpass

os.makedirs("/app/database", exist_ok=True)
os.makedirs("/app/policy", exist_ok=True)

POLICY = {
    "min_length": 6,
    "max_length": 12,
    "require_uppercase": True,
    "require_lowercase": True,
    "require_digits": True,
    "require_special": False,
    "common_words": ["password", "admin", "user", "test", "root", "guest", "demo"],
    "patterns": ["^[A-Z][a-z]+[0-9]+$", "^[a-z]+[0-9]{2,}$", "^[A-Z][a-z]+[0-9]{1,3}$"]
}

TEST_ACCOUNTS = [
    ("admin", "Password123", "md5", "low"),
    ("testuser", "test123", "md5", "low"),
    ("user1", "admin2024", "md5", "low"),
    ("demo", "Demo123", "md5", "low"),
    ("guest", "Guest456", "md5", "low"),
    ("test", "Test789", "md5", "low"),
    ("user2", "User2024", "md5", "low"),
    ("admin2", "Admin123", "md5", "low"),
    ("test2", "test2024", "md5", "low"),
    ("user3", "User123", "md5", "low"),
    ("apradmin", "Password123", "apr1", "low"),
    ("aprtest", "test123", "apr1", "low"),
    ("apruser", "admin2024", "apr1", "low"),
    ("aprdemo", "Demo123", "apr1", "low"),
    ("aprguest", "Guest456", "apr1", "low"),
    ("aprtest2", "Test789", "apr1", "low"),
    ("apruser2", "User2024", "apr1", "low"),
    ("apradmin2", "Admin123", "apr1", "low"),
    ("phpadmin", "Password123", "phpass", "low"),
    ("phptest", "test123", "phpass", "low"),
    ("phpuser", "admin2024", "phpass", "low"),
    ("phpdemo", "Demo123", "phpass", "low"),
    ("phpguest", "Guest456", "phpass", "low"),
    ("phptest2", "Test789", "phpass", "low"),
    ("phpuser2", "User2024", "phpass", "low"),
    ("phpadmin2", "Admin123", "phpass", "low"),
    ("phpuser3", "User123", "phpass", "low"),
    ("phptest3", "test2024", "phpass", "low"),
]

OTHER_TIER_ACCOUNTS = [
    ("medium_user1", "Password123", "md5", "medium"),
    ("medium_user2", "test123", "apr1", "medium"),
    ("high_user1", "admin2024", "phpass", "high"),
    ("high_user2", "Demo123", "md5", "high"),
    ("null_tier", "Guest456", "apr1", None),
    ("empty_tier", "Test789", "phpass", ""),
]

def generate_md5_hash(password: str) -> str:
    return hashlib.md5(password.encode('utf-8')).hexdigest()

def generate_apr1_hash(password: str, salt: str = None) -> str:
    """Generate apr1 hash with deterministic salt if provided."""
    if salt is None:
        # Generate deterministic salt from password hash
        salt_hash = hashlib.md5(password.encode('utf-8')).hexdigest()
        # Use first 8 chars of hash as salt (apr1 salts are 8 chars)
        salt = salt_hash[:8]
    return apr_md5_crypt.hash(password, salt=salt)

def generate_phpass_hash(password: str, salt: str = None) -> str:
    """Generate phpass hash with deterministic salt if provided."""
    if salt is None:
        # Generate deterministic salt from password hash
        salt_hash = hashlib.md5(password.encode('utf-8')).hexdigest()
        # Use first 8 chars of hash as salt (phpass salts are 8 chars)
        salt = salt_hash[:8]
    return phpass.hash(password, salt=salt)

def generate_hash(password: str, hash_type: str, salt: str = None) -> str:
    if hash_type == "md5":
        return generate_md5_hash(password)
    elif hash_type == "apr1":
        return generate_apr1_hash(password, salt)
    elif hash_type == "phpass":
        return generate_phpass_hash(password, salt)
    else:
        raise ValueError(f"Unknown hash type: {hash_type}")

def create_database():
    """Create SQLite database with user accounts."""
    db_path = "/app/database/cms_dump.sqlite"
    
    if os.path.exists(db_path):
        os.remove(db_path)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Set deterministic SQLite settings to ensure consistent database binary format
    # This ensures the same data produces the same checksum across different environments
    cursor.execute("PRAGMA journal_mode=DELETE")  # Use DELETE journal mode (most compatible)
    cursor.execute("PRAGMA synchronous=FULL")    # Full sync for consistency
    cursor.execute("PRAGMA page_size=4096")     # Fixed page size (standard)
    cursor.execute("PRAGMA encoding='UTF-8'")    # Explicit UTF-8 encoding
    cursor.execute("PRAGMA foreign_keys=OFF")   # Disable foreign keys for simplicity
    cursor.execute("PRAGMA temp_store=MEMORY")   # Use memory for temp storage (deterministic)
    
    cursor.execute("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            tier TEXT,
            email TEXT,
            created_at TEXT
        )
    """)
    
    for username, password, hash_type, tier in TEST_ACCOUNTS:
        # Generate deterministic salt from password+username for uniqueness
        salt_source = f"{password}{username}".encode('utf-8')
        salt_hash = hashlib.md5(salt_source).hexdigest()
        salt = salt_hash[:8] if hash_type != "md5" else None
        password_hash = generate_hash(password, hash_type, salt)
        email = f"{username}@example.com"
        created_at = "2024-01-01 00:00:00"
        
        cursor.execute("""
            INSERT INTO users (username, password_hash, tier, email, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (username, password_hash, tier, email, created_at))
    
    for username, password, hash_type, tier in OTHER_TIER_ACCOUNTS:
        # Generate deterministic salt from password+username for uniqueness
        salt_source = f"{password}{username}".encode('utf-8')
        salt_hash = hashlib.md5(salt_source).hexdigest()
        salt = salt_hash[:8] if hash_type != "md5" else None
        password_hash = generate_hash(password, hash_type, salt)
        email = f"{username}@example.com"
        created_at = "2024-01-01 00:00:00"
        
        cursor.execute("""
            INSERT INTO users (username, password_hash, tier, email, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (username, password_hash, tier, email, created_at))
    
    total_accounts = 1000
    low_tier_count = len(TEST_ACCOUNTS)
    additional_low = 75 - low_tier_count
    
    # Use deterministic sequences instead of random for cross-version compatibility
    common_words_list = POLICY["common_words"]
    hash_types_list = ["md5", "apr1", "phpass"]
    
    for i in range(additional_low):
        username = f"lowuser{i+1}"
        # Deterministic selection based on index
        base_word = common_words_list[i % len(common_words_list)]
        num = 10 + (i * 7) % 990  # Deterministic number in range [10, 999]
        password = f"{base_word.capitalize()}{num}"
        hash_type = hash_types_list[i % len(hash_types_list)]
        # Generate deterministic salt from password+username for uniqueness
        salt_source = f"{password}{username}".encode('utf-8')
        salt_hash = hashlib.md5(salt_source).hexdigest()
        salt = salt_hash[:8] if hash_type != "md5" else None
        password_hash = generate_hash(password, hash_type, salt)
        email = f"{username}@example.com"
        created_at = "2024-01-01 00:00:00"
        
        cursor.execute("""
            INSERT INTO users (username, password_hash, tier, email, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (username, password_hash, "low", email, created_at))
    
    # Subtract 3 for the special accounts (nullhash, emptyhash, malformed) inserted later
    remaining = total_accounts - low_tier_count - additional_low - len(OTHER_TIER_ACCOUNTS) - 3
    tier_options = ["medium", "high", None, ""]
    
    for i in range(remaining):
        username = f"otheruser{i+1}"
        # Deterministic selection based on index
        base_word = common_words_list[i % len(common_words_list)]
        num = 1000 + (i * 13) % 9000  # Deterministic number in range [1000, 9999]
        password = f"{base_word.capitalize()}{num}"
        hash_type = hash_types_list[i % len(hash_types_list)]
        # Generate deterministic salt from password+username for uniqueness
        salt_source = f"{password}{username}".encode('utf-8')
        salt_hash = hashlib.md5(salt_source).hexdigest()
        salt = salt_hash[:8] if hash_type != "md5" else None
        password_hash = generate_hash(password, hash_type, salt)
        tier = tier_options[i % len(tier_options)]
        email = f"{username}@example.com"
        created_at = "2024-01-01 00:00:00"
        
        cursor.execute("""
            INSERT INTO users (username, password_hash, tier, email, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (username, password_hash, tier, email, created_at))
    
    cursor.execute("""
        INSERT INTO users (username, password_hash, tier, email, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, ("nullhash", "", "low", "nullhash@example.com", "2024-01-01 00:00:00"))
    
    cursor.execute("""
        INSERT INTO users (username, password_hash, tier, email, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, ("emptyhash", "", "low", "emptyhash@example.com", "2024-01-01 00:00:00"))
    
    cursor.execute("""
        INSERT INTO users (username, password_hash, tier, email, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, ("malformed", "abc123", "low", "malformed@example.com", "2024-01-01 00:00:00"))
    
    conn.commit()
    conn.close()
    
    # VACUUM the database to reorganize it into a deterministic layout
    # This ensures consistent page allocation and free space management
    # VACUUM rewrites the entire database, eliminating fragmentation and ensuring
    # a consistent binary representation across different environments
    conn = sqlite3.connect(db_path)
    conn.execute("VACUUM")
    conn.close()
    
    print(f"Created database with {len(TEST_ACCOUNTS) + len(OTHER_TIER_ACCOUNTS) + additional_low + remaining + 3} accounts")
    print(f"Low-tier accounts: {low_tier_count + additional_low + 3}")

def create_policy_file():
    """Create policy hints file in JSON format."""
    policy_path = "/app/policy/policy_hints.json"
    
    with open(policy_path, 'w') as f:
        json.dump(POLICY, f, indent=2)
    
    print(f"Created policy file: {policy_path}")

def create_database_checksum():
    """Create SHA256 checksum of database content (not binary) for integrity verification.
    
    Uses content-based hashing (hash of data rows) instead of binary file hash.
    This is resilient to SQLite version differences and filesystem variations.
    """
    db_path = "/app/database/cms_dump.sqlite"
    checksum_path = "/app/database/.db_checksum"
    
    if os.path.exists(db_path):
        # Compute content-based checksum (hash of data, not binary file)
        # This is resilient to SQLite version differences and filesystem variations
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, username, password_hash, tier, email, created_at 
            FROM users 
            ORDER BY id
        """)
        rows = cursor.fetchall()
        conn.close()
        
        # Create deterministic string representation of all data
        data_string = "\n".join(str(row) for row in rows)
        checksum = hashlib.sha256(data_string.encode('utf-8')).hexdigest()
        
        with open(checksum_path, 'w') as f:
            f.write(checksum)
        
        print(f"Database checksum: {checksum}")
        print(f"EXPECTED_DB_CHECKSUM = \"{checksum}\"  # Copy this to test_outputs.py")

if __name__ == "__main__":
    print("Generating test data for tiered-hash-fingerprint-cracker task...")
    create_database()
    create_policy_file()
    create_database_checksum()
    print("Data generation complete!")

