import httpx
from typing import Optional, List
from datetime import datetime, timedelta
import pytz
from ..config import get_settings
from ..schemas.trip import FlightSearchResponse

# Timezone mapping for major airports
AIRPORT_TIMEZONES = {
    "JFK": "America/New_York",
    "LAX": "America/Los_Angeles",
    "SFO": "America/Los_Angeles",
    "ORD": "America/Chicago",
    "LHR": "Europe/London",
    "CDG": "Europe/Paris",
    "FRA": "Europe/Berlin",
    "NRT": "Asia/Tokyo",
    "HND": "Asia/Tokyo",
    "SIN": "Asia/Singapore",
    "HKG": "Asia/Hong_Kong",
    "DXB": "Asia/Dubai",
    "SYD": "Australia/Sydney",
    "ICN": "Asia/Seoul",
    "PEK": "Asia/Shanghai",
    "PVG": "Asia/Shanghai",
    "BKK": "Asia/Bangkok",
    "AMS": "Europe/Amsterdam",
    "MUC": "Europe/Berlin",
    "MAD": "Europe/Madrid",
    "FCO": "Europe/Rome",
    "YYZ": "America/Toronto",
    "YVR": "America/Vancouver",
    "MEX": "America/Mexico_City",
    "GRU": "America/Sao_Paulo",
    "EZE": "America/Argentina/Buenos_Aires",
    "JNB": "Africa/Johannesburg",
    "DEL": "Asia/Kolkata",
    "BOM": "Asia/Kolkata",
    "KUL": "Asia/Kuala_Lumpur",
}


class FlightAPIService:
    def __init__(self):
        self.settings = get_settings()
        self.base_url = "http://api.aviationstack.com/v1"

    async def search_flight(self, flight_number: str, date: Optional[str] = None) -> Optional[FlightSearchResponse]:
        """Search for a flight by flight number using AviationStack API."""
        if not self.settings.aviationstack_api_key:
            # Return mock data if no API key
            return self._get_mock_flight(flight_number)

        params = {
            "access_key": self.settings.aviationstack_api_key,
            "flight_iata": flight_number,
        }

        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(f"{self.base_url}/flights", params=params)
                response.raise_for_status()
                data = response.json()

                if data.get("data") and len(data["data"]) > 0:
                    flight = data["data"][0]
                    return self._parse_flight_data(flight)
            except Exception as e:
                print(f"Flight API error: {e}")
                return self._get_mock_flight(flight_number)

        return None

    def _parse_flight_data(self, flight: dict) -> FlightSearchResponse:
        """Parse AviationStack API response into FlightSearchResponse."""
        departure = flight.get("departure", {})
        arrival = flight.get("arrival", {})
        airline = flight.get("airline", {})

        dep_airport = departure.get("iata", "")
        arr_airport = arrival.get("iata", "")

        dep_tz_str = departure.get("timezone", AIRPORT_TIMEZONES.get(dep_airport, "UTC"))
        arr_tz_str = arrival.get("timezone", AIRPORT_TIMEZONES.get(arr_airport, "UTC"))

        # Parse times - API returns local times, we need to localize them
        dep_time_str = departure.get("scheduled", "")
        arr_time_str = arrival.get("scheduled", "")

        # Parse as naive datetime first, then localize to correct timezone
        dep_naive = datetime.fromisoformat(dep_time_str.replace("Z", "").replace("+00:00", "")[:19])
        arr_naive = datetime.fromisoformat(arr_time_str.replace("Z", "").replace("+00:00", "")[:19])

        dep_tz = pytz.timezone(dep_tz_str)
        arr_tz = pytz.timezone(arr_tz_str)

        dep_time = dep_tz.localize(dep_naive)
        arr_time = arr_tz.localize(arr_naive)

        return FlightSearchResponse(
            flight_number=flight.get("flight", {}).get("iata", ""),
            airline=airline.get("name", "Unknown Airline"),
            origin_city=departure.get("airport", ""),
            origin_airport=dep_airport,
            origin_timezone=dep_tz_str,
            destination_city=arrival.get("airport", ""),
            destination_airport=arr_airport,
            destination_timezone=arr_tz_str,
            departure_time=dep_time,
            arrival_time=arr_time,
            status=flight.get("flight_status"),
        )

    def _get_mock_flight(self, flight_number: str) -> FlightSearchResponse:
        """Return mock flight data for development/testing."""
        # Common routes for testing
        mock_routes = {
            "UA100": ("SFO", "America/Los_Angeles", "EWR", "America/New_York", 5.5),
            "BA178": ("LHR", "Europe/London", "JFK", "America/New_York", 8.0),
            "SQ21": ("SIN", "Asia/Singapore", "EWR", "America/New_York", 18.5),
            "SQ22": ("EWR", "America/New_York", "SIN", "Asia/Singapore", 18.5),
            "QF11": ("SYD", "Australia/Sydney", "LAX", "America/Los_Angeles", 13.5),
            "QF12": ("LAX", "America/Los_Angeles", "SYD", "Australia/Sydney", 15.0),
            "CX880": ("HKG", "Asia/Hong_Kong", "JFK", "America/New_York", 16.0),
            "CX881": ("JFK", "America/New_York", "HKG", "Asia/Hong_Kong", 16.0),
        }

        if flight_number.upper() in mock_routes:
            route = mock_routes[flight_number.upper()]
            now = datetime.now(pytz.UTC)
            dep_time = (now + timedelta(days=1)).replace(hour=10, minute=0, second=0, microsecond=0)
            arr_time = dep_time + timedelta(hours=route[4])

            return FlightSearchResponse(
                flight_number=flight_number.upper(),
                airline="Mock Airline",
                origin_city=f"{route[0]} International",
                origin_airport=route[0],
                origin_timezone=route[1],
                destination_city=f"{route[2]} International",
                destination_airport=route[2],
                destination_timezone=route[3],
                departure_time=dep_time,
                arrival_time=arr_time,
                status="scheduled",
            )

        # Default mock response
        now = datetime.now(pytz.UTC)
        return FlightSearchResponse(
            flight_number=flight_number,
            airline="Mock Airline",
            origin_city="San Francisco International",
            origin_airport="SFO",
            origin_timezone="America/Los_Angeles",
            destination_city="London Heathrow",
            destination_airport="LHR",
            destination_timezone="Europe/London",
            departure_time=now.replace(hour=18, minute=0, second=0, microsecond=0),
            arrival_time=now.replace(hour=11, minute=0, second=0, microsecond=0),
            status="scheduled",
        )

    def get_timezone_offset(self, timezone_str: str) -> float:
        """Get UTC offset in hours for a timezone."""
        tz = pytz.timezone(timezone_str)
        # Use naive datetime and localize it for pytz compatibility
        now_naive = datetime.utcnow()
        localized = tz.localize(datetime(now_naive.year, now_naive.month, now_naive.day, 12, 0, 0))
        offset = localized.utcoffset()
        if offset:
            return offset.total_seconds() / 3600
        return 0.0
