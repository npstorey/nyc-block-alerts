"""Tests for address parser utilities."""
import pytest
from backend.utils.address_parser import parse_street_segment, clean_address, extract_borough


def test_parse_street_segment():
    """Test parsing street segment from text."""
    text = "WEST 48 STREET between 6 AVENUE and 7 AVENUE"
    result = parse_street_segment(text)

    assert result is not None
    assert result[0] == "WEST 48 STREET"
    assert result[1] == "6 AVENUE"
    assert result[2] == "7 AVENUE"


def test_parse_street_segment_no_match():
    """Test parsing text without street segment."""
    text = "Just a random street name"
    result = parse_street_segment(text)

    assert result is None


def test_clean_address():
    """Test address cleaning."""
    address = "  123   MAIN   ST  "
    result = clean_address(address)

    assert result == "123 Main St"


def test_extract_borough():
    """Test borough extraction from address."""
    assert extract_borough("123 Main St, Brooklyn, NY") == "Brooklyn"
    assert extract_borough("456 Park Ave, Manhattan, NY") == "Manhattan"
    assert extract_borough("789 Unknown St, NY") is None
