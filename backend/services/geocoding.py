"""Geocoding service for NYC addresses."""
import httpx
import logging
from typing import Optional, Dict, Any
from backend.config import settings

logger = logging.getLogger(__name__)


class GeocodingResult:
    """Geocoding result data."""

    def __init__(self, data: Dict[str, Any]):
        self.success = data.get("success", False)
        self.normalized_address = data.get("normalized_address")
        self.latitude = data.get("latitude")
        self.longitude = data.get("longitude")
        self.bbl = data.get("bbl")
        self.block_id = data.get("block_id")
        self.borough = data.get("borough")
        self.error = data.get("error")

    def is_valid(self) -> bool:
        """Check if geocoding was successful."""
        return self.success and self.latitude and self.longitude and self.block_id


class NYCGeocodingService:
    """Service for geocoding NYC addresses using NYC Geoclient API."""

    def __init__(self):
        self.app_id = settings.nyc_geoclient_app_id
        self.app_key = settings.nyc_geoclient_app_key
        self.base_url = "https://api.nyc.gov/geo/geoclient/v2"

    async def geocode_address(self, address: str) -> GeocodingResult:
        """
        Geocode an NYC address using NYC Geoclient API.

        Args:
            address: Full address string (e.g., "123 Main St, Brooklyn, NY")

        Returns:
            GeocodingResult with normalized address, coordinates, and block info
        """
        if not self.app_id or not self.app_key:
            logger.warning("NYC Geoclient API credentials not configured")
            return await self._fallback_geocode(address)

        try:
            # Use the search endpoint for free-form address search
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{self.base_url}/search.json",
                    params={
                        "input": address,
                        "app_id": self.app_id,
                        "app_key": self.app_key
                    }
                )

                if response.status_code != 200:
                    logger.error(f"Geoclient API error: {response.status_code}")
                    return await self._fallback_geocode(address)

                data = response.json()

                # Check if we got results
                if not data.get("results") or len(data["results"]) == 0:
                    logger.warning(f"No results for address: {address}")
                    return GeocodingResult({
                        "success": False,
                        "error": "Address not found"
                    })

                # Get the first (best) result
                result = data["results"][0]
                response_data = result.get("response", {})

                # Extract coordinates
                latitude = response_data.get("latitude") or response_data.get("latitudeInternalLabel")
                longitude = response_data.get("longitude") or response_data.get("longitudeInternalLabel")

                # Extract BBL (Borough-Block-Lot)
                bbl = response_data.get("bbl")

                # Extract block ID (first 6 digits of BBL = borough code + block number)
                block_id = None
                if bbl and len(bbl) >= 6:
                    block_id = bbl[:6]

                # Build normalized address
                normalized_address = self._build_normalized_address(response_data)

                return GeocodingResult({
                    "success": True,
                    "normalized_address": normalized_address,
                    "latitude": float(latitude) if latitude else None,
                    "longitude": float(longitude) if longitude else None,
                    "bbl": bbl,
                    "block_id": block_id,
                    "borough": response_data.get("borough") or response_data.get("boroughName")
                })

        except Exception as e:
            logger.error(f"Error geocoding address '{address}': {e}")
            return await self._fallback_geocode(address)

    def _build_normalized_address(self, data: Dict[str, Any]) -> str:
        """Build normalized address from Geoclient response."""
        parts = []

        # House number
        if data.get("houseNumber"):
            parts.append(data["houseNumber"])

        # Street name
        street_name = data.get("firstStreetNameNormalized") or data.get("streetName")
        if street_name:
            parts.append(street_name)

        # Borough
        borough = data.get("boroughName") or data.get("borough")
        if borough:
            parts.append(borough)

        # Zip code
        if data.get("zipCode"):
            parts.append(f"NY {data['zipCode']}")
        else:
            parts.append("NY")

        return ", ".join(parts)

    async def _fallback_geocode(self, address: str) -> GeocodingResult:
        """
        Fallback geocoding using Nominatim (OpenStreetMap).

        Only used if NYC Geoclient API fails or is not configured.
        """
        if not settings.use_geocoding_fallback:
            return GeocodingResult({
                "success": False,
                "error": "Geocoding failed and fallback is disabled"
            })

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    "https://nominatim.openstreetmap.org/search",
                    params={
                        "q": f"{address}, New York City, NY",
                        "format": "json",
                        "limit": 1,
                        "addressdetails": 1
                    },
                    headers={
                        "User-Agent": "NYC-Block-Alerts/1.0"
                    }
                )

                if response.status_code != 200 or not response.json():
                    return GeocodingResult({
                        "success": False,
                        "error": "Fallback geocoding failed"
                    })

                result = response.json()[0]

                # Nominatim doesn't provide BBL, so we create a simple block ID
                # based on rounded coordinates (this is less accurate but works as fallback)
                lat = float(result["lat"])
                lon = float(result["lon"])
                block_id = f"F{int(lat * 1000)}_{int(abs(lon) * 1000)}"  # F for fallback

                return GeocodingResult({
                    "success": True,
                    "normalized_address": result.get("display_name"),
                    "latitude": lat,
                    "longitude": lon,
                    "bbl": None,
                    "block_id": block_id,
                    "borough": None
                })

        except Exception as e:
            logger.error(f"Fallback geocoding error: {e}")
            return GeocodingResult({
                "success": False,
                "error": f"Geocoding failed: {str(e)}"
            })

    async def reverse_geocode(self, latitude: float, longitude: float) -> Optional[str]:
        """
        Reverse geocode coordinates to an address.

        Args:
            latitude: Latitude
            longitude: Longitude

        Returns:
            Address string or None if failed
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    "https://nominatim.openstreetmap.org/reverse",
                    params={
                        "lat": latitude,
                        "lon": longitude,
                        "format": "json"
                    },
                    headers={
                        "User-Agent": "NYC-Block-Alerts/1.0"
                    }
                )

                if response.status_code == 200:
                    result = response.json()
                    return result.get("display_name")

        except Exception as e:
            logger.error(f"Reverse geocoding error: {e}")

        return None


# Singleton instance
geocoding_service = NYCGeocodingService()
