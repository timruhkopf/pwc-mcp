# Bundestag MCP with Groq Integration
This project implements a command-line chat client based on the Model Context Protocol (MCP) 
to analyze German Bundestag data. It integrates with the Groq language model API for 
natural language interaction, and uses an MCP server that interfaces with the 
DIP Bundestag API to fetch faction and personnel data.

## Features
* Connects to an MCP server which accesses the DIP API for Bundestag data such as faction distribution and politician details.

* Uses Groq LLM API with function calling (tool-calling) following MCP standard.

* Executes user queries in natural language, dynamically invoking appropriate data query tools.

* Supports interactive chat session in terminal.

* Tool results are fetched via MCP, then interpreted and formatted by the LLM.

* Designed for easy extensibility and integration with other MCP servers or tools.

## Getting Started
Prerequisites
Python 3.10+

API keys for:

* [Groq API](https://www.groq.com/) (GROQ_API_KEY)

* [DIP Bundestag API](https://dip.bundestag.de/%C3%BCber-dip/hilfe/api) (DIP_API_KEY)

## Installation
Clone the repository and navigate to the root folder.

Create a `.env` file with the following environment variables:


```text
GROQ_API_KEY=your_groq_api_key_here
DIP_API_KEY=your_dip_api_key_here
ROOT_DIR=path_to_project_root
DATA_DIR=path_to_your_data_dir
```

Install the package in editable mode using `uv`:

```text
uv pip install -e .
```

Run the interactive chat client on the command line:

```text
chat
```

## Usage
Launch chat command to start the terminal chat interface.

Ask natural language questions like:

* `Wie ist die Fraktionsverteilung in der 20. Wahlperiode?`

* `Search for politician named Steffen`

* `What's the faction breakdown for electoral period 20?`

The system will use the Groq LLM to understand your query and call the appropriate MCP tools for data retrieval.
Tool responses will be summarized and formatted into concise answers by the LLM.

Type `exit` or `quit` to end the session.

## Architecture Overview
* Client (BundestagMCPClient): Sets up MCP connection via stdio, integrates Groq's LLM with MCP tool calls.

* MCP Server: Custom server connects to DIP API endpoints, providing data tools for faction and personnel info.

* Tool-Calling: The Groq LLM receives tool definitions from MCP, and can call these tools programmatically based on user queries.

* Data Storage: Fetched data are serialized as JSON for reproducibility and later analysis 

* Environment: Configured through .env file to keep API keys and root directory flexible.

## References
* MCP and Groq integration docs: [Groq MCP documentation](https://modelcontextprotocol.io/docs/learn/architecture)

* DIP Bundestag API: [DIP API Documentation](https://dip.bundestag.de/%C3%BCber-dip/hilfe/api) and for
a comprehensive [DIP API doc](https://dip.bundestag.de/documents/informationsblatt_zur_dip_api.pdf#page=1.14)

* Model Context Protocol (MCP): [MCP overview](https://modelcontextprotocol.io/)


## License
This project is provided as a demonstration of MCP-based AI tool integration and is open for educational and experimental use.
