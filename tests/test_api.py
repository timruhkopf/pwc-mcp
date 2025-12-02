import asyncio
import json
from pathlib import Path

from dotenv import load_dotenv
from src.api_bundestag import BundestagAPI
from src.mcp_server_bundestag import MCPBundestagServer

from tempfile import TemporaryFile

load_dotenv()

async def test_api():
    """Test the BundestagAPI directly"""
    print("=" * 60)
    print("Testing BundestagAPI")
    print("=" * 60)

    bapi = BundestagAPI()

    # Test 1: Fetch politicians
    print("\n1. Fetching politicians for Wahlperiode 20...")
    politicians = bapi.get_politicians(wahlperiode=20, limit=10)
    print(f"   Found {politicians.get('numFound', 0)} politicians")
    print(f"   Retrieved {len(politicians.get('documents', []))} in this batch")

    # Test 2: Extract faction data
    print("\n2. Extracting faction data...")
    faction_data = bapi.extract_faction_data(politicians)
    print(f"   Total politicians analyzed: {faction_data['total_politicians']}")
    print(f"   Factions found: {len(faction_data['faction_distribution'])}")

    # Test 3: Pretty print results
    print("\n3. Faction Distribution:")
    for faction, stats in faction_data['faction_distribution'].items():
        print(f"   {faction}: {stats['count']} ({stats['percentage']}%)")

    # Test 4: Save to file
    print("\n4. Saving to JSON...")
    with TemporaryFile(mode="w+", encoding="utf-8") as f:
        json.dump(faction_data, f, ensure_ascii=False, indent=2)
        temp_filename = f.name
    print(f"   ✓ Saved to temporary file: {temp_filename}")

    # remove "data" dir in current directory created on bapi init
    # Path(__file__).parent.joinpath("data").rmdir()

    return faction_data




if __name__ == "__main__":
    print("Bundestag MCP Debugging Suite\n")

    load_dotenv()

    # Run tests
    asyncio.run(test_api())

    print("\nAll debug tests completed!")
