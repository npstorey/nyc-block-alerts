"""Utility functions for generating secure tokens."""
import secrets


def generate_verification_token(length: int = 32) -> str:
    """
    Generate a secure verification token.

    Args:
        length: Length of the token in bytes (default: 32)

    Returns:
        URL-safe token string
    """
    return secrets.token_urlsafe(length)


def generate_manage_token(length: int = 32) -> str:
    """
    Generate a secure management token.

    Args:
        length: Length of the token in bytes (default: 32)

    Returns:
        URL-safe token string
    """
    return secrets.token_urlsafe(length)
