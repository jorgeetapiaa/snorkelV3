"""Module A: Email normalization utilities with decorator support."""

def normalize_email(email: str) -> str:
    """
    Normalize an email address for hashing.

    Args:
        email: The email address to normalize

    Returns:
        Lowercased email address
    """
    if not email:
        return ""
    return email.lower().strip()


def get_email_domain(email: str) -> str:
    """
    Extract domain from email address.

    Args:
        email: The email address

    Returns:
        Domain part of email (after @)
    """
    if "@" not in email:
        return ""
    return email.split("@", 1)[1].lower()
