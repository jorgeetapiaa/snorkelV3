"""Factory pattern for creating hash functions based on account metadata."""

import hashlib
from module_a import normalize_email


class HashFormatFactory:
    """Factory for determining hash format based on account metadata."""

    @staticmethod
    def create_hash_function(created_before_2020: bool, migrated: bool,
                           email_domain: str = None, password_length: int = None,
                           user_category: str = None, user_id: int = None):
        """
        Factory method to determine hash format based on multiple conditions.

        Format priority (checked in order):
        1. Legacy domain (legacy.com) → old format (email not lowercased, colon)
        2. Admin category → admin format (lowercase email, underscore separator)
        3. Short password (< 8) → old format (email not lowercased, colon)
        4. Both old AND migrated → special format (lowercase email, double colon)
        5. Migrated only → migrated format (lowercase email, pipe separator)
        6. Old only → old format (email not lowercased, colon)
        7. Default → standard format (lowercase email, colon)
        """

        # Priority 1: Legacy domain
        if email_domain and email_domain.lower() == "legacy.com":
            def hash_func(email: str, password: str) -> str:
                input_str = f"{email}:{password}"
                return hashlib.md5(input_str.encode('utf-8')).hexdigest()
            return hash_func

        # Priority 2: Admin category
        if user_category == "admin":
            def hash_func(email: str, password: str) -> str:
                normalized_email = normalize_email(email)
                input_str = f"{normalized_email}_{password}"
                return hashlib.md5(input_str.encode('utf-8')).hexdigest()
            return hash_func

        # Priority 3: Short password
        if password_length is not None and password_length < 8:
            def hash_func(email: str, password: str) -> str:
                input_str = f"{email}:{password}"
                return hashlib.md5(input_str.encode('utf-8')).hexdigest()
            return hash_func

        # Priority 4: Both old AND migrated (special case)
        if created_before_2020 and migrated:
            def hash_func(email: str, password: str) -> str:
                normalized_email = normalize_email(email)
                input_str = f"{normalized_email}::{password}"  # Double colon
                return hashlib.md5(input_str.encode('utf-8')).hexdigest()
            return hash_func

        # Priority 5: Migrated only
        if migrated:
            def hash_func(email: str, password: str) -> str:
                normalized_email = normalize_email(email)
                input_str = f"{normalized_email}|{password}"
                return hashlib.md5(input_str.encode('utf-8')).hexdigest()
            return hash_func

        # Priority 6: Old only
        if created_before_2020:
            def hash_func(email: str, password: str) -> str:
                input_str = f"{email}:{password}"
                return hashlib.md5(input_str.encode('utf-8')).hexdigest()
            return hash_func

        # Priority 7: Default (standard format)
        def hash_func(email: str, password: str) -> str:
            normalized_email = normalize_email(email)
            input_str = f"{normalized_email}:{password}"
            return hashlib.md5(input_str.encode('utf-8')).hexdigest()
        return hash_func

