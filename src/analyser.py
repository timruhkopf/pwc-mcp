import json
import logging
from datetime import datetime
from typing import Dict, Any
from pathlib import Path
import os

import requests
from groq import Groq
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Constants
DIP_API_BASE = "https://search.dip.bundestag.de/api/v1"
OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)

TEMPLATE_FRACTION_ANALYSIS = """Analysiere die folgende Fraktionsverteilung im deutschen Bundestag (Wahlperiode {wahlperiode}):

Gesamtzahl der Politiker: {total_politicians}

Fraktionsverteilung:
{distribution_text}

Erstelle eine prägnante Analyse dieser Verteilung in 4-5 Sätzen auf Deutsch. Betone Mehrheitsverhältnisse und auffällige Verteilungen."""


class DIPParliamentAnalyzer:
    """Main analyzer class implementing MCP tools"""

    def __init__(
            self,
            groq_api_key: str = None,
            dip_api_key: str = None,
            **kwargs
    ):
        """
        Initialize analyzer with API keys and model parameters

        :param groq_api_key: Create your Groq account at https://groq.com/ and get an API key
        :param dip_api_key: Get a free DIP API key at https://dip.bundestag.de/api-key
        :param kwargs: Model hyperparameters for Groq API calls. Check out the Groq model docs for options.
        """
        self.groq_api_key = groq_api_key or os.getenv("GROQ_API_KEY")
        self.groq_client = Groq(api_key=self.groq_api_key) if self.groq_api_key else None
        self.dip_api_key = dip_api_key or os.getenv("DIP_API_KEY")
        self.model_params = {
            'model': "groq/compound-mini",
            'temperature': 0.7,
            'max_tokens': 600
        }
        self.model_params.update(kwargs)

    def fetch_politicians_data(self, wahlperiode: int = 20) -> Dict[str, Any]:
        """
        MCP Tool: Fetch politicians data from DIP API

        Args:
            wahlperiode: Electoral period number (default: 20)

        Returns:
            Raw API response data
        """
        try:
            logger.info(f"Fetching data for Wahlperiode {wahlperiode}...")

            # Construct API request
            url = f"{DIP_API_BASE}/person"
            params = {
                "f.wahlperiode": wahlperiode,
                "format": "json"
            }
            headers = {
                "Accept": "application/json"
            }

            if self.dip_api_key:
                headers.update({
                    "Authorization": f"APIKey {self.dip_api_key}",
                })
                logger.debug("Using configured DIP API key for request (key not logged).")

            # Execute the API request
            response = requests.get(url, params=params, headers=headers, timeout=30)
            response.raise_for_status()

            data = response.json()
            logger.info(f"Successfully fetched {len(data.get('documents', []))} politicians")

            data['wahlperiode'] = wahlperiode  # Add wahlperiode to data for reference
            return data

        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed: {e}")
            raise

    def process_fraction_data(self, api_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        MCP Tool: Process and calculate fraction distribution

        Args:
            api_data: Raw API response

        Returns:
            Processed fraction distribution data
        """
        try:
            logger.info("Processing fraction data...")

            if not api_data.get('documents'):
                raise ValueError("No documents found in API response")

            fraction_count = {}
            total_politicians = 0

            for politician in api_data['documents']:
                # Extract fraction information with fallbacks

                if 'fraktion' in politician.keys():
                    fraction = politician.get('fraktion')[0]

                elif 'fraktion' not in politician.keys() and 'person_roles' in politician.keys():
                    # corner case for functionaries (e.g. Staatsmin.)
                    for role in politician['person_roles']:
                        if 'fraktion' in role.keys() and role['fraktion']:
                            fraction = role['fraktion']
                            break

                else:
                    fraction = ['Unbekannt']

                fraction_count[fraction] = fraction_count.get(fraction, 0) + 1
                total_politicians += 1

            # Calculate percentages and sort
            fraction_distribution = [
                {
                    'name': name,
                    'count': count,
                    'percentage': round((count / total_politicians) * 100, 2)
                }
                for name, count in fraction_count.items()
            ]

            fraction_distribution.sort(key=lambda x: x['count'], reverse=True)

            processed_data = {
                'wahlperiode': api_data.get('wahlperiode'),
                'total_politicians': total_politicians,
                'fraction_distribution': fraction_distribution,
                'raw_counts': fraction_count,
                'timestamp': datetime.now().isoformat(),
                'metadata': {
                    'source': 'DIP Bundestag API',
                    'api_version': 'v1'
                }
            }

            logger.info(
                f"Processed {total_politicians} politicians into {len(fraction_count)} fractions")

            return processed_data

        except Exception as e:
            logger.error(f"Data processing failed: {e}")
            raise

    def save_to_json(self, data: Dict[str, Any], filename: str = None) -> str:
        """
        MCP Tool: Save processed data to JSON file

        Args:
            data: Processed data to save
            filename: Optional custom filename

        Returns:
            Path to saved file
        """
        try:
            if filename is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"fraction_distribution_{timestamp}.json"

            filepath = OUTPUT_DIR / filename

            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            logger.info(f"Data saved to {filepath}")
            return str(filepath)

        except Exception as e:
            logger.error(f"Failed to save JSON: {e}")
            raise

    def generate_ai_analysis(self, processed_data: Dict[str, Any]) -> str:
        """
        MCP Tool: Generate AI analysis using Groq

        Args:
            processed_data: Processed fraction distribution data

        Returns:
            AI-generated analysis text
        """
        try:
            if not self.groq_client:
                logger.warning("No Groq API key provided, skipping AI analysis")
                return "AI-Analyse übersprungen (kein API-Schlüssel konfiguriert)"

            logger.info("Generating AI analysis...")

            # Prepare prompt
            distribution_text = "\n".join([
                f"- {f['name']}: {f['count']} Personen ({f['percentage']}%)"
                for f in processed_data['fraction_distribution']
            ])

            prompt = TEMPLATE_FRACTION_ANALYSIS.format(
                wahlperiode=processed_data.get("wahlperiode"),
                total_politicians=processed_data["total_politicians"],
                distribution_text=distribution_text,
            )

            # Call Groq API
            chat_completion = self.groq_client.chat.completions.create(
                messages=[
                    {
                        "role": "system",
                        "content": "Du bist ein sachlicher politischer Analyst, der Parlamentsdaten objektiv interpretiert."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                # oohhh look a set of hyperparameters :)
                **self.model_params
            )

            analysis = chat_completion.choices[0].message.content
            logger.info("AI analysis generated successfully")

            return analysis

        except Exception as e:
            logger.error(f"AI analysis failed: {e}")
            return f"AI-Analyse fehlgeschlagen: {str(e)}"

    def full_analysis_pipeline(self, wahlperiode: int = 20) -> Dict[str, Any]:
        """
        Execute complete MCP analysis pipeline

        Args:
            wahlperiode: Electoral period to analyze

        Returns:
            Complete analysis results
        """
        logger.info("Starting full analysis pipeline...")

        raw_data = self.fetch_politicians_data(wahlperiode)
        processed_data = self.process_fraction_data(raw_data)
        json_path = self.save_to_json(processed_data)
        ai_analysis = self.generate_ai_analysis(processed_data)

        # Combine results
        results = {
            **processed_data,
            'ai_analysis': ai_analysis,
            'json_file': json_path
        }

        logger.info("Analysis pipeline completed successfully")

        return results


if __name__ == '__main__':

    # Load environment variables
    load_dotenv()

    analyzer = DIPParliamentAnalyzer()
    analysis_results = analyzer.full_analysis_pipeline(wahlperiode=20)

    # Print summary
    print(f"Analyse für Wahlperiode {analysis_results['wahlperiode']}:")
    print(f"Gesamtzahl der Politiker: {analysis_results['total_politicians']}")
    print("Fraktionsverteilung:")
    for fraction in analysis_results['fraction_distribution']:
        print(f" - {fraction['name']}: {fraction['count']} Personen ({fraction['percentage']}%)")
    print("\nAI-Analyse:")
    print(analysis_results['ai_analysis'])
    print(f"\nDaten gespeichert in: {analysis_results['json_file']}")
