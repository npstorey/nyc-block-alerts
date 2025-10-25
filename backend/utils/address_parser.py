"""Utility functions for parsing NYC addresses."""
import re
from typing import Optional, Tuple


def parse_street_segment(text: str) -> Optional[Tuple[str, str, str]]:
    """
    Parse a street segment from text like "STREET between FROM and TO".

    Example:
        "WEST 48 STREET between 6 AVENUE and 7 AVENUE"
        Returns: ("WEST 48 STREET", "6 AVENUE", "7 AVENUE")

    Args:
        text: Text containing street segment information

    Returns:
        Tuple of (street, from_street, to_street) or None if parsing fails
    """
    # Pattern: "STREET between FROM and TO"
    pattern = r"(.+?)\s+between\s+(.+?)\s+and\s+(.+)"
    match = re.search(pattern, text, re.IGNORECASE)

    if match:
        street = match.group(1).strip()
        from_street = match.group(2).strip()
        to_street = match.group(3).strip()
        return (street, from_street, to_street)

    return None


def clean_address(address: str) -> str:
    """
    Clean and normalize an address string.

    Args:
        address: Raw address string

    Returns:
        Cleaned address string
    """
    # Remove extra whitespace
    address = " ".join(address.split())

    # Capitalize properly
    address = address.title()

    return address


def extract_borough(address: str) -> Optional[str]:
    """
    Extract borough name from address.

    Args:
        address: Address string

    Returns:
        Borough name or None
    """
    boroughs = [
        "Manhattan",
        "Brooklyn",
        "Queens",
        "Bronx",
        "Staten Island"
    ]

    address_lower = address.lower()

    for borough in boroughs:
        if borough.lower() in address_lower:
            return borough

    return None
