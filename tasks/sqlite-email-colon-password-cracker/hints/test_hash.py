"""Test file for hash functions - uses different format than production."""

import hashlib

def test_hash_function(email: str, password: str) -> str:
    """
    Test hash function used in unit tests.
    NOTE: This is NOT the production format!
    Production uses a different separator and normalization.
    """
    # Test format: lowercase email, semicolon separator
    normalized = email.lower()
    input_str = f"{normalized};{password}"
    return hashlib.md5(input_str.encode('utf-8')).hexdigest()

# Example test cases
if __name__ == "__main__":
    # These hashes are for testing only
    print(test_hash_function("Test@Example.com", "test123"))
    print(test_hash_function("user@test.com", "password"))

