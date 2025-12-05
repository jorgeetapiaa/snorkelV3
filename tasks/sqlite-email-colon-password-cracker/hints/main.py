"""Main script demonstrating password hashing usage with factory pattern."""

from module_b import hash_password
from hash_factory import HashFormatFactory

def main():
    """Example usage of the hashing modules."""
    email = "User@Example.com"
    password = "test123"

    # Example 1: Standard format
    hash_standard = hash_password(email, password,
                                  email_domain="example.com",
                                  user_category="standard")
    print(f"Standard format hash: {hash_standard}")

    # Example 2: Legacy domain format
    hash_legacy = hash_password("user@legacy.com", password,
                               email_domain="legacy.com")
    print(f"Legacy domain hash: {hash_legacy}")

    # Example 3: Admin format
    hash_admin = hash_password("admin@example.com", password,
                              user_category="admin")
    print(f"Admin format hash: {hash_admin}")

    # Example 4: Short password format
    hash_short = hash_password(email, "short",
                              password_length=5)
    print(f"Short password hash: {hash_short}")

    # Example 5: Using factory directly
    factory = HashFormatFactory()
    hash_func = factory.create_hash_function(
        created_before_2020=False,
        migrated=True,
        email_domain="example.com"
    )
    hash_migrated = hash_func(email, password)
    print(f"Migrated format hash: {hash_migrated}")

if __name__ == "__main__":
    main()
