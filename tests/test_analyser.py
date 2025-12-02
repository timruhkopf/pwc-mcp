import asyncio
import json
from pathlib import Path

from dotenv import load_dotenv
from src.api_bundestag import BundestagAPI
from src.mcp_server_bundestag import MCPBundestagServer

from tempfile import TemporaryFile

load_dotenv()


async def debug_api():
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


async def debug_mcp_handlers():
    """Test MCP server handlers without starting the server"""
    print("\n" + "=" * 60)
    print("Testing MCP Server Handlers")
    print("=" * 60)

    server = MCPBundestagServer()

    # Test faction distribution handler
    print("\n1. Testing faction distribution handler...")
    args = {
        "wahlperiode": 20,
        "limit": 50,
        "save_file": True
    }
    result = await server._handle_faction_distribution(args)
    print(f"   Result type: {type(result)}")
    print(f"   Content preview: {result[0].text[:200]}...")

    # Test search politician handler
    print("\n2. Testing search politician handler...")
    args = {
        "name": "Steffen",
        "wahlperiode": 20
    }
    result = await server._handle_search_politician(args)
    print(f"   Result: {result[0].text[:300]}...")

    # Path(__file__).parent.joinpath("data").rmdir()


if __name__ == "__main__":
    print("Bundestag MCP Debugging Suite\n")

    load_dotenv()

    # Run tests
    asyncio.run(debug_api())
    asyncio.run(debug_mcp_handlers())

    print("\nAll debug tests completed!")
