"""DEPRECATED: Old hash function - DO NOT USE IN PRODUCTION."""

import hashlib

def old_hash_function(email: str, password: str) -> str:
    """
    DEPRECATED: This function is no longer used.
    It uses SHA1 instead of MD5, which is incorrect for the current system.
    """
    # WARNING: This is the OLD format, not the current one
    input_str = f"{email.lower()}#{password}"  # Uses # separator and SHA1
    return hashlib.sha1(input_str.encode('utf-8')).hexdigest()

