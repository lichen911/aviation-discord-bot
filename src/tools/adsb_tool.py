"""ADS-B API Tool for querying airplane data from adsb.lol"""

import aiohttp
from typing import Any, Dict, List, Optional


class ADSBTool:
    """Tool for querying ADS-B airplane data from adsb.lol API"""

    BASE_URL = "https://api.adsb.lol"

    @staticmethod
    def get_tool_definition() -> Dict[str, Any]:
        """Return the tool definition for Claude's tool use"""
        return {
            "name": "query_aircraft",
            "description": """Query real-time aircraft data from ADS-B Exchange.
            You can search for aircraft by various criteria including callsign, registration,
            aircraft type, location, squawk code, ICAO hex, or get special categories like
            military aircraft or aircraft with privacy addresses.""",
            "input_schema": {
                "type": "object",
                "properties": {
                    "query_type": {
                        "type": "string",
                        "enum": [
                            "callsign",
                            "registration",
                            "aircraft_type",
                            "icao_hex",
                            "squawk",
                            "location",
                            "military",
                            "privacy"
                        ],
                        "description": """The type of query to perform:
                        - callsign: Search by flight callsign (e.g., 'UAL123')
                        - registration: Search by aircraft registration (e.g., 'N12345')
                        - aircraft_type: Search by aircraft type (e.g., 'B738', 'A320')
                        - icao_hex: Search by ICAO hex code (e.g., 'A12B34')
                        - squawk: Search by transponder squawk code (e.g., '7700')
                        - location: Search within radius of coordinates
                        - military: Get all military aircraft
                        - privacy: Get all aircraft with privacy ICAO addresses"""
                    },
                    "value": {
                        "type": "string",
                        "description": "The search value (callsign, registration, type code, etc.). Not required for 'military' or 'privacy' queries."
                    },
                    "latitude": {
                        "type": "number",
                        "description": "Latitude for location-based queries (-90 to 90)"
                    },
                    "longitude": {
                        "type": "number",
                        "description": "Longitude for location-based queries (-180 to 180)"
                    },
                    "radius": {
                        "type": "number",
                        "description": "Search radius in nautical miles for location queries"
                    }
                },
                "required": ["query_type"]
            }
        }

    @staticmethod
    async def execute(
        query_type: str,
        value: Optional[str] = None,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        radius: Optional[float] = None
    ) -> str:
        """
        Execute an ADS-B query

        Args:
            query_type: Type of query to perform
            value: Search value (callsign, registration, etc.)
            latitude: Latitude for location queries
            longitude: Longitude for location queries
            radius: Radius in nautical miles for location queries

        Returns:
            JSON string with aircraft data or error message
        """
        try:
            # Build the API endpoint based on query type
            if query_type == "callsign":
                if not value:
                    return "Error: callsign value is required"
                endpoint = f"/v2/callsign/{value.upper()}"

            elif query_type == "registration":
                if not value:
                    return "Error: registration value is required"
                endpoint = f"/v2/reg/{value.upper()}"

            elif query_type == "aircraft_type":
                if not value:
                    return "Error: aircraft_type value is required"
                endpoint = f"/v2/type/{value.upper()}"

            elif query_type == "icao_hex":
                if not value:
                    return "Error: icao_hex value is required"
                endpoint = f"/v2/icao/{value.upper()}"

            elif query_type == "squawk":
                if not value:
                    return "Error: squawk value is required"
                endpoint = f"/v2/sqk/{value}"

            elif query_type == "location":
                if latitude is None or longitude is None or radius is None:
                    return "Error: latitude, longitude, and radius are required for location queries"
                endpoint = f"/v2/lat/{latitude}/lon/{longitude}/dist/{radius}"

            elif query_type == "military":
                endpoint = "/v2/mil"

            elif query_type == "privacy":
                endpoint = "/v2/pia"

            else:
                return f"Error: Unknown query type '{query_type}'"

            # Make the API request
            url = f"{ADSBTool.BASE_URL}{endpoint}"
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                    if response.status == 200:
                        data = await response.json()

                        # Format the response
                        if "ac" in data and isinstance(data["ac"], list):
                            aircraft_count = len(data["ac"])

                            if aircraft_count == 0:
                                return f"No aircraft found for query: {query_type} = {value}"

                            # Limit to first 10 aircraft to avoid overwhelming responses
                            aircraft_list = data["ac"][:10]

                            result = f"Found {aircraft_count} aircraft"
                            if aircraft_count > 10:
                                result += f" (showing first 10)"
                            result += ":\n\n"

                            for idx, aircraft in enumerate(aircraft_list, 1):
                                result += f"{idx}. "

                                # Add registration
                                if "r" in aircraft:
                                    result += f"Registration: {aircraft['r']}, "

                                # Add callsign
                                if "flight" in aircraft:
                                    result += f"Callsign: {aircraft['flight'].strip()}, "

                                # Add aircraft type
                                if "t" in aircraft:
                                    result += f"Type: {aircraft['t']}, "

                                # Add altitude
                                if "alt_baro" in aircraft:
                                    result += f"Altitude: {aircraft['alt_baro']} ft, "

                                # Add ground speed
                                if "gs" in aircraft:
                                    result += f"Speed: {aircraft['gs']} kts, "

                                # Add position
                                if "lat" in aircraft and "lon" in aircraft:
                                    result += f"Position: ({aircraft['lat']:.4f}, {aircraft['lon']:.4f}), "

                                # Add squawk
                                if "squawk" in aircraft:
                                    result += f"Squawk: {aircraft['squawk']}, "

                                # Remove trailing comma and space
                                result = result.rstrip(", ") + "\n"

                            return result.strip()
                        else:
                            return f"Unexpected API response format: {data}"

                    elif response.status == 404:
                        return f"No aircraft found for query: {query_type} = {value}"
                    else:
                        error_text = await response.text()
                        return f"API error (status {response.status}): {error_text}"

        except aiohttp.ClientTimeout:
            return "Error: Request timed out. The ADS-B API may be slow or unavailable."
        except Exception as e:
            return f"Error querying ADS-B API: {str(e)}"
