"""Module B: Password hashing utilities using factory pattern."""

from hash_factory import HashFormatFactory

def hash_password(email: str, password: str,
                 use_old_format: bool = False,
                 use_migrated_format: bool = False,
                 email_domain: str = None,
                 password_length: int = None,
                 user_category: str = None,
                 user_id: int = None) -> str:
    """
    Hash a password using the format determined by HashFormatFactory.

    This function uses the factory pattern to determine the correct hash format
    based on multiple account metadata fields. The factory checks conditions
    in priority order to determine the format.

    Args:
        email: User's email address
        password: Plaintext password
        use_old_format: Legacy parameter (for backward compatibility)
        use_migrated_format: Legacy parameter (for backward compatibility)
        email_domain: Domain part of email (e.g., "legacy.com")
        password_length: Length of password
        user_category: Category of user (e.g., "admin", "legacy", "standard")
        user_id: User ID (for potential ID-based format selection)

    Returns:
        MD5 hash as hexadecimal string
    """
    # Use factory to get appropriate hash function
    hash_func = HashFormatFactory.create_hash_function(
        created_before_2020=use_old_format,
        migrated=use_migrated_format,
        email_domain=email_domain,
        password_length=password_length,
        user_category=user_category,
        user_id=user_id
    )

    return hash_func(email, password)
