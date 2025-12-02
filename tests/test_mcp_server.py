import asyncio

from dotenv import load_dotenv
from src.mcp_server_bundestag import MCPBundestagServer

load_dotenv()

# FIXME: make propper assert statements!

async def test_mcp_server():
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

    asyncio.run(test_mcp_server())

    print("\nAll debug tests completed!")
