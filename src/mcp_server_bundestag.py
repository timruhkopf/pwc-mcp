"""
MCP Server for German Parliament (Bundestag) Faction Analysis

This server implements the Model Context Protocol (MCP) to provide tools
for analyzing faction distribution in the German Bundestag using the DIP API.

"""

import asyncio
import json
import logging
from datetime import datetime

from dotenv import load_dotenv
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from src.api_bundestag import BundestagAPI

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("bundestag-mcp")

FACTION_SUMMARY_TEMPLATE = """\
Faction Distribution Analysis - Wahlperiode {wahlperiode}

Total Politicians Analyzed: {total_politicians}
Analysis Timestamp: {timestamp}

Faction Breakdown:
"""


class MCPBundestagServer:
    """MCP Server implementation for Bundestag data analysis"""

    def __init__(self):
        self.server = Server("bundestag-analysis")
        self.api = BundestagAPI()
        self._setup_handlers()

    def _setup_handlers(self):
        """Register MCP protocol handlers"""

        @self.server.list_tools()
        async def list_tools() -> list[Tool]:
            """List available MCP tools"""

            # TODO: refactor this into a resource type ( since we only have read access without
            #  side effects )
            return [
                Tool(
                    name="get_faction_distribution",
                    description=(
                        "Analyzes the faction distribution in the German Bundestag "
                        "for a specific electoral period (Wahlperiode). Returns detailed "
                        "statistics including counts and percentages per faction, and "
                        "saves results as JSON."
                    ),
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "wahlperiode": {
                                "type": "integer",
                                "description": "Electoral period number (e.g., 20 for the 20th Wahlperiode)",
                                "default": 20
                            },

                            "save_file": {
                                "type": "boolean",
                                "description": "Whether to save results to JSON file",
                                "default": True
                            }
                        },
                        "required": []
                    }
                ),
                # An alternative tool to make life more interesting ;)
                # i.e. when the model is supposed to choose the right tool,
                # it actually has to find out which one to use
                Tool(
                    name="search_politician",
                    description=(
                        "Search for specific politicians by name in the DIP database. "
                        "Returns biographical information and faction affiliation."
                    ),
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "name": {
                                "type": "string",
                                "description": "Name or partial name of the politician to search for"
                            },
                            "wahlperiode": {
                                "type": "integer",
                                "description": "Optional: Filter by electoral period",
                                "default": 20
                            }
                        },
                        "required": ["name"]
                    }
                )
            ]

        @self.server.call_tool()
        async def call_tool(name: str, arguments: dict) -> list[TextContent]:
            """Execute MCP tool calls"""

            try:
                if name == "get_faction_distribution":
                    return await self._handle_faction_distribution(arguments)
                elif name == "search_politician":
                    return await self._handle_search_politician(arguments)
                else:
                    raise ValueError(f"Unknown tool: {name}")

            except Exception as e:
                logger.error(f"Tool execution failed: {e}")
                return [TextContent(
                    type="text",
                    text=f"Error executing tool: {str(e)}"
                )]

    async def _handle_faction_distribution(self, args: dict) -> list[TextContent]:
        """Handle faction distribution analysis"""
        wahlperiode = args.get("wahlperiode", 20)
        limit = args.get("limit", 1000)
        save_file = args.get("save_file", True)

        # Fetch data from API
        logger.info(f"Analyzing faction distribution for Wahlperiode {wahlperiode}")
        raw_data = self.api.get_politicians(wahlperiode, limit)

        # Process data
        faction_data = self.api.extract_faction_data(raw_data)

        # Save to file if requested
        if save_file:
            filename = f"faction_distribution_wp{wahlperiode}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            filepath = self.api.data_dir / filename

            # TODO every api call will write; let us check if we detected a change? and return
            #  the most recent file otherwise?
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(faction_data, f, ensure_ascii=False, indent=2)

            logger.info(f"Saved results to {filepath}")

        # Format response for LLM
        response_text = self._format_faction_summary(faction_data)

        return [TextContent(
            type="text",
            text=response_text
        )]

    async def _handle_search_politician(self, args: dict) -> list[TextContent]:
        """Handle politician search"""
        name = args.get("name", "")
        wahlperiode = args.get("wahlperiode", 20)

        # Fetch data and filter by name
        raw_data = self.api.get_politicians(wahlperiode)
        faction_data = self.api.extract_faction_data(raw_data)

        # Search for matching politicians
        matches = [
            p for p in faction_data["politicians"]
            if name.lower() in p["name"].lower()
        ]

        if not matches:
            response = f"No politicians found matching '{name}' in Wahlperiode {wahlperiode}"
        else:
            response = f"Found {len(matches)} politician(s) matching '{name}':\n\n"
            for p in matches[:10]:  # Limit to 10 results
                response += f"- {p['name']}\n  Faction: {p['faction']}\n  ID: {p['id']}\n\n"

        return [TextContent(type="text", text=response)]

    def _format_faction_summary(self, data: dict) -> str:
        """Format faction data for LLM consumption"""
        summary = FACTION_SUMMARY_TEMPLATE.format(
            wahlperiode=data['wahlperiode'],
            total_politicians=data['total_politicians'],
            timestamp=data['timestamp']
        )
        # Sort by count descending
        sorted_factions = sorted(
            data['faction_distribution'].items(),
            key=lambda x: x[1]['count'],
            reverse=True
        )

        for faction, stats in sorted_factions:
            summary += f"\n{faction}:\n"
            summary += f"  - Count: {stats['count']}\n"
            summary += f"  - Percentage: {stats['percentage']}%\n"

        return summary

    async def run(self):
        """Start the MCP server"""
        logger.info("Starting Bundestag MCP Server...")
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                self.server.create_initialization_options()
            )


async def main():
    """entry point"""
    server = MCPBundestagServer()
    await server.run()


if __name__ == "__main__":
    load_dotenv()

    asyncio.run(main())
