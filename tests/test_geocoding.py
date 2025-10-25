"""Tests for geocoding service."""
import pytest
from backend.services.geocoding import NYCGeocodingService


@pytest.mark.asyncio
async def test_geocode_address():
    """Test geocoding a valid NYC address."""
    service = NYCGeocodingService()

    # Test with a known address (Brooklyn Borough Hall)
    result = await service.geocode_address("209 Joralemon Street, Brooklyn, NY")

    assert result.success
    assert result.latitude is not None
    assert result.longitude is not None
    # Brooklyn coordinates should be around 40.69, -73.99
    assert 40.6 < result.latitude < 40.8
    assert -74.1 < result.longitude < -73.9


@pytest.mark.asyncio
async def test_geocode_invalid_address():
    """Test geocoding an invalid address."""
    service = NYCGeocodingService()

    result = await service.geocode_address("Not a real address 99999")

    # Should fail gracefully
    assert not result.success or result.error is not None


@pytest.mark.asyncio
async def test_geocode_address_with_block_id():
    """Test that geocoding returns a block ID."""
    service = NYCGeocodingService()

    result = await service.geocode_address("123 Main Street, Brooklyn, NY")

    if result.success:
        # If geocoding succeeded, should have block_id
        assert result.block_id is not None
        # Block ID should be at least 6 characters (borough code + block number)
        assert len(result.block_id) >= 6
