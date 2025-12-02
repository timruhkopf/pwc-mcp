import asyncio
import json

from dotenv import load_dotenv

from src.mcp_client import BundestagMCPClient


# FIXME: make propper assert statements!

async def debug_bundestag_mcp_client():
    """Comprehensive test cases for BundestagMCPClient debugging"""
    print("\n" + "=" * 70)
    print("Testing Bundestag MCP Client Components")
    print("=" * 70)

    # Test 1: Client Initialization
    print("\n1. Testing client initialization...")
    try:
        client = BundestagMCPClient()  # TODO Use dummy key for init test
        print("   Client initialized successfully")
    except Exception as e:
        print(f"   Init failed: {e}")

    # Test 2: MCP Server Connection (requires bundestag_mcp_server.py)
    print("\n2. Testing MCP server connection...")
    client = BundestagMCPClient()
    try:
        await client.connect()

    except FileNotFoundError:
        print("    bundestag_mcp_server.py not found - skipping connection tests")
        return
    except Exception as e:
        print(f"   Connection failed: {e}")
        return

    # Test 3: Tool Schema Conversion
    print("\n3. Testing tool schema conversion...")
    groq_tools = client._convert_tools_for_groq()
    print(f"   Converted {len(groq_tools)} tools to Groq format")
    print(f"   First tool schema: {json.dumps(groq_tools[0], indent=2)[:300]}...")

    # Test 4: Direct Tool Execution (bypasses LLM)
    print("\n4. Testing direct tool execution...")
    if client.available_tools:
        first_tool = client.available_tools[0]
        print(f"   Testing tool: {first_tool.name}")

        # Simple args based on common schema patterns
        test_args = {"wahlperiode": 20} if "wahlperiode" in str(first_tool.inputSchema) else {}
        if not test_args:
            test_args = {"query": "Steffen"}  # Fallback for search

        try:
            result = await client._execute_tool_call(first_tool.name, test_args)
            print(f"   Tool executed: {result[:200]}...")
        except Exception as e:
            print(f"   Tool execution failed: {e}")
    else:
        print("   No tools available for testing")



async def example_usage():
    """Demonstrate programmatic usage"""
    print("Running example queries...\n")

    client = BundestagMCPClient()

    try:
        await client.connect()

        # Example 1: Get faction distribution
        print("\n" + "=" * 60)
        print("Example 1: Faction Distribution")
        print("=" * 60)
        response1 = await client.chat(
            "Wie ist die Fraktionsverteilung in der 20. Wahlperiode?"
        )
        print(response1)

        # Example 2: Search politician
        print("\n" + "=" * 60)
        print("Example 2: Search Politician")
        print("=" * 60)
        response2 = await client.chat(
            "Find information about politicians named Steffen in the 20th electoral period"
        )
        print(response2)

    except Exception as e:
        print(f"\nError: {e}\n")

    finally:
        await client.close()



if __name__ == '__main__':
    load_dotenv()

    asyncio.run(debug_bundestag_mcp_client())
