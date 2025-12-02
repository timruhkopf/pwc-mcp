"""
Module to interact with the German Bundestag DIP API to fetch politician data
and analyze faction distribution.

"""

import os
from datetime import datetime
from pathlib import Path

import requests
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("bundestag-mcp")

class BundestagAPI:
    """Handles all interactions with the DIP API"""
    DIP_BASE_URL = "https://search.dip.bundestag.de/api/v1"

    def __init__(self, dip_api_key=None):
        data_dir = os.getenv("DATA_DIR") or "./data"
        self.data_dir = Path(os.path.expandvars((data_dir)))
        self.data_dir.mkdir(exist_ok=True)

        self.base_url = self.DIP_BASE_URL

        self.dip_api_key = dip_api_key or os.getenv("DIP_API_KEY")

        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": f"APIKey {self.dip_api_key}"
        })

    def get_politicians(self, wahlperiode: int = 20, limit: int = -1) -> dict:
        """
        Fetch politicians from the DIP API for a specific electoral period.

        Args:
            wahlperiode: Electoral period (Wahlperiode)
            limit: Maximum number of results

        Returns:
            API response as dictionary
        """
        endpoint = f"{self.base_url}/person"

        params = {
            "f.wahlperiode": wahlperiode,
            "format": "json",
            "cursor": "*"
        }

        if limit > 0:
            params["rows"] = limit

        try:
            logger.info(f"Fetching politicians for Wahlperiode {wahlperiode}")
            response = self.session.get(endpoint, params=params, timeout=30)
            response.raise_for_status()
            response_json = response.json()
            response_json["wahlperiode"] = wahlperiode  # Add for reference
            return response_json
        except requests.RequestException as e:
            logger.error(f"API request failed: {e}")
            raise

    def extract_faction_data(self, api_response: dict) -> dict:
        """
        Extract and process faction affiliation data from API response.

        Args:
            api_response: Raw API response

        Returns:
            Processed faction statistics
        """
        documents = api_response.get("documents", [])
        faction_counts = {}
        total_politicians = 0
        politician_details = []

        for politician in documents:

            name = f"{politician.get('vorname')} {politician.get('nachname')}".strip()

            faction = politician.get("fraktion", [])
            if len(faction) == 0:

                for role in politician.get("person_roles", []):
                    if 'fraktion' in role.keys():
                        faction = role.get("fraktion", "Unknown")
                        break
                else:
                    # didn't find a faction in any role.
                    faction = "Unknown"

            else:
                faction = faction[0]  # Take the first faction if multiple

            # Count factions
            # Fixme: 'Die Linke' and 'Die Linke (Gruppe)' should be merged?
            faction_counts[faction] = faction_counts.get(faction, 0) + 1
            total_politicians += 1

            politician_details.append({
                "name": name,
                "faction": faction,
                "id": politician.get("id", "")
            })

        # Calculate percentages
        faction_percentages = {
            faction: {
                "count": count,
                "percentage": round(
                    (count / total_politicians * 100), 2
                ) if total_politicians > 0 else 0
            }
            for faction, count in faction_counts.items()
        }

        return {
            "wahlperiode": api_response.get('wahlperiode'),
            "total_politicians": total_politicians,
            "faction_distribution": faction_percentages,
            "politicians": politician_details,
            "timestamp": datetime.now().isoformat(),
            "metadata": {
                "num_hits": api_response.get("numFound", 0),
                "cursor": api_response.get("cursor", "")
            }
        }
