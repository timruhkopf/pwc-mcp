"""
MCP Client with Groq Integration for Bundestag Analysis

This client connects to the MCP server and uses Groq's LLM API
to provide natural language interaction with tool calling.

A few nice resources to get me started with MCP:
- https://www.linkedin.com/pulse/model-context-protocol-quick-start-guide-amritesh-anand--yqx7c/
- https://modelcontextprotocol.io/docs/learn/architecture (ff chapters)

Dependencies:
pip install groq mcp
"""

import asyncio
import json
import os
from contextlib import AsyncExitStack
from pathlib import Path
from typing import Any, Optional

from dotenv import load_dotenv
from groq import Groq
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class BundestagMCPClient:
    """MCP Client with Groq LLM for natural language queries"""

    def __init__(self, groq_api_key: Optional[str] = None):
        """
        Initialize the MCP client with Groq integration.

        Args:
            groq_api_key: Groq API key (or set GROQ_API_KEY env var)
        """
        self.groq_api_key = groq_api_key or os.getenv("GROQ_API_KEY")
        if not self.groq_api_key:
            raise ValueError("GROQ_API_KEY must be provided or set as environment variable")

        self.groq_client = Groq(api_key=self.groq_api_key)
        self.session: Optional[ClientSession] = None
        self.exit_stack = AsyncExitStack()
        self.available_tools = []

    async def connect(self):
        """Connect to the MCP server"""

        import os
        from pathlib import Path

        env = os.environ.copy()
        env['PYTHONPATH'] = str(Path(__file__).parent.parent)  # project root
        env['PYTHONUNBUFFERED'] = '1'

        server_params = StdioServerParameters(
            command="python",
            args=["-m", "src.mcp_server_bundestag"],  # server file
            env=env  # without this, the server file is not found
        )

        # Establish connection
        # stdio_transport = await self.exit_stack.enter_async_context(stdio_client(server_params))
        # self.stdio, self.write = stdio_transport
        # self.session = await self.exit_stack.enter_async_context(
        #     ClientSession(self.stdio, self.write))

        # open and store the context manager explicitly
        self._stdio_ctx = stdio_client(server_params)
        self.stdio, self.write = await self._stdio_ctx.__aenter__()

        self._session_ctx = ClientSession(self.stdio, self.write)
        self.session = await self._session_ctx.__aenter__()

        await self.session.initialize()

        # List available tools
        tools_response = await self.session.list_tools()
        self.available_tools = tools_response.tools

        # TODO factor this into a log statement
        print(f"Connected to MCP server. Available tools: {len(self.available_tools)}")
        for tool in self.available_tools:
            print(f"  - {tool.name}: {tool.description}")

    def _convert_tools_for_groq(self) -> list[dict]:
        """
        Convert MCP tool definitions to Groq's function calling format.

        Groq uses OpenAI's function calling schema.
        """
        groq_tools = []

        for tool in self.available_tools:
            groq_tool = {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.inputSchema
                }
            }
            groq_tools.append(groq_tool)

        return groq_tools

    async def _execute_tool_call(self, tool_name: str, tool_args: dict) -> str:
        """Execute a tool call through MCP and return the result"""
        if not self.session:
            raise RuntimeError("Not connected to MCP server")

        print(f"\n Executing tool: {tool_name}")
        print(f"   Arguments: {json.dumps(tool_args, indent=2)}")

        result = await self.session.call_tool(tool_name, tool_args)

        # Extract text from result
        response_text = ""
        for content in result.content:
            if hasattr(content, 'text'):
                response_text += content.text

        return response_text

    async def chat(self, user_message: str, model: str = "llama-3.3-70b-versatile", **kwargs) -> str:
        """
        Process user query with tool calling support.

        Args:
            user_message: User's natural language query
            model: Groq model to use (default: llama-3.3-70b-versatile)
                   Options: llama-3.3-70b-versatile, mixtral-8x7b-32768,
                           llama-3.1-70b-versatile

        Returns:
            LLM's response
        """
        if not self.session:
            raise RuntimeError("Not connected to MCP server. Call connect() first.")

        messages = [
            {
                "role": "system",
                "content": (
                    "You are a helpful assistant that analyzes German Bundestag data. "
                    "You have access to tools that can fetch and analyze faction distribution "
                    "and search for politicians. Use these tools when needed to answer questions. "
                    "When presenting results, format them in a concise, readable way in German or "
                    "English as appropriate with roughly 4-5 Sentences."
                    "Touch on possible majorities and interesting distributional properties"

                )
            },
            {
                "role": "user",
                "content": user_message
            }
        ]

        # Convert MCP tools to Groq format
        groq_tools = self._convert_tools_for_groq()

        # Initial LLM call with tool definitions
        print(f"\nProcessing query: {user_message}")

        model_kwargs = {
            'model' : model,
            'temperature': 0.7,
            'max_tokens': 600
        }
        model_kwargs.update(kwargs)

        response = self.groq_client.chat.completions.create(

            messages=messages,
            tools=groq_tools,
            tool_choice="auto",
            **model_kwargs

        )

        assistant_message = response.choices[0].message

        # Check if LLM wants to use tools
        if assistant_message.tool_calls:
            # Execute all tool calls
            messages.append({
                "role": "assistant",
                "content": assistant_message.content or "",
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments
                        }
                    }
                    for tc in assistant_message.tool_calls
                ]
            })

            for tool_call in assistant_message.tool_calls:
                tool_name = tool_call.function.name
                tool_args = json.loads(tool_call.function.arguments)

                # Execute through MCP
                tool_result = await self._execute_tool_call(tool_name, tool_args)

                # Add tool result to messages
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "name": tool_name,
                    "content": tool_result
                })

            # Get final response from LLM with tool results
            print("\nGenerating final response...")
            final_response = self.groq_client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=0.5,
                max_tokens=4096
            )

            return final_response.choices[0].message.content

        else:
            # No tool calls needed
            return assistant_message.content or "No response generated."

    async def close(self):
        print("Closing MCP…")
        if self.session:
            await self._session_ctx.__aexit__(None, None, None)
        if hasattr(self, "_stdio_ctx"):
            await self._stdio_ctx.__aexit__(None, None, None)
        print("Disconnected.")


async def interactive_mode():
    """Run interactive chat session"""
    print("=" * 60)
    print("Bundestag Faction Analysis - MCP + Groq Chat Interface")
    print("=" * 60)

    # Get API key
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        api_key = input("Enter your Groq API key: ").strip()

    # Initialize client
    client = BundestagMCPClient(groq_api_key=api_key)

    try:
        await client.connect()

        print("\nReady! Ask questions about German Bundestag data.")
        print("Examples:")
        print("  - Wie ist die Fraktionsverteilung in der 20. Wahlperiode?")
        print("  - Search for politician named Steffen")
        print("  - What's the faction breakdown for electoral period 20?")
        print("\nType 'exit' to quit.\n")

        while True:
            try:
                user_input = input(">>>").strip()

                if not user_input:
                    continue

                if user_input.lower() in ['exit', 'quit', 'bye']:
                    print("Goodbye!")
                    break

                # Process query
                response = await client.chat(user_input)
                print(f"\nAssistant: {response}\n")

            except KeyboardInterrupt:
                print("\n\nInterrupted. Goodbye!")
                break
            except Exception as e:
                print(f"\nError: {e}\n")

    except Exception as e:
        print(f"\nError: {e}\n")

    finally:
        await client.close()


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

def main():
    load_dotenv()
    asyncio.run(interactive_mode())



if __name__ == "__main__":
    import sys

    load_dotenv()

    if len(sys.argv) > 1 and sys.argv[1] == "example":
        # Run examples
        asyncio.run(example_usage())
    else:
        # Interactive mode
        asyncio.run(interactive_mode())
