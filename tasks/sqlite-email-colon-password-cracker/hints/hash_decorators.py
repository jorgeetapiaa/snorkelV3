"""Hash decorators for modifying hash behavior based on conditions."""

from functools import wraps
from module_a import normalize_email, get_email_domain


def legacy_domain_format(func):
    """Decorator: Use old format (no lowercase) for legacy.com domains."""
    @wraps(func)
    def wrapper(email: str, password: str, **kwargs):
        domain = get_email_domain(email)
        if domain == "legacy.com":
            # Legacy domain: email NOT lowercased, colon separator
            input_str = f"{email}:{password}"
            import hashlib
            return hashlib.md5(input_str.encode('utf-8')).hexdigest()
        return func(email, password, **kwargs)
    return wrapper


def short_password_format(func):
    """Decorator: Short passwords (< 8 chars) use old format regardless of flags."""
    @wraps(func)
    def wrapper(email: str, password: str, password_length: int = None, **kwargs):
        if password_length is not None and password_length < 8:
            # Short passwords: old format
            input_str = f"{email}:{password}"
            import hashlib
            return hashlib.md5(input_str.encode('utf-8')).hexdigest()
        return func(email, password, password_length=password_length, **kwargs)
    return wrapper


def admin_account_format(func):
    """Decorator: Admin accounts use special format with underscore separator."""
    @wraps(func)
    def wrapper(email: str, password: str, user_category: str = None, **kwargs):
        if user_category == "admin":
            # Admin format: lowercase(email) + "_" + password
            normalized_email = normalize_email(email)
            input_str = f"{normalized_email}_{password}"
            import hashlib
            return hashlib.md5(input_str.encode('utf-8')).hexdigest()
        return func(email, password, user_category=user_category, **kwargs)
    return wrapper

