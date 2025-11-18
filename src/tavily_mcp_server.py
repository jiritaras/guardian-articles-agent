#!/usr/bin/env python3
"""
Tavily MCP Server
Provides web search and content extraction capabilities through MCP protocol.
"""

import asyncio
import os
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from tavily import TavilyClient

# Initialize Tavily client
tavily_api_key = os.getenv("TAVILY_API_KEY")
if not tavily_api_key:
    raise ValueError("TAVILY_API_KEY environment variable is required")

tavily_client = TavilyClient(api_key=tavily_api_key)

# Create MCP server
app = Server("tavily-mcp-server")


@app.list_tools()
async def list_tools() -> list[Tool]:
    """List available Tavily tools."""
    return [
        Tool(
            name="tavily_search",
            description=(
                "Search the web using Tavily's AI-powered search engine. "
                "Returns relevant web pages with titles, URLs, and content snippets. "
                "Supports domain filtering, time range filtering, and advanced search options."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query to execute"
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of results to return (default: 5)",
                        "default": 5
                    },
                    "include_domains": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of domains to include in search (e.g., ['guardian.co.uk'])"
                    },
                    "search_depth": {
                        "type": "string",
                        "enum": ["basic", "advanced"],
                        "description": "Search depth: 'basic' for quick results, 'advanced' for comprehensive search",
                        "default": "advanced"
                    },
                    "time_range": {
                        "type": "string",
                        "description": "Time range filter: 'day', 'week', 'month', 'year'"
                    }
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="tavily_extract",
            description=(
                "Extract full content from specific URLs. "
                "Retrieves clean, parsed text content from web pages. "
                "Useful for getting complete article text after finding URLs via search."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "urls": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of URLs to extract content from (max 20)"
                    },
                    "extract_depth": {
                        "type": "string",
                        "enum": ["basic", "advanced"],
                        "description": "Extraction depth: 'advanced' for complex pages with tables",
                        "default": "advanced"
                    }
                },
                "required": ["urls"]
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    """Execute Tavily tool calls."""
    
    if name == "tavily_search":
        query = arguments.get("query")
        max_results = arguments.get("max_results", 5)
        include_domains = arguments.get("include_domains")
        search_depth = arguments.get("search_depth", "advanced")
        time_range = arguments.get("time_range")
        
        # Perform search
        search_params = {
            "query": query,
            "max_results": max_results,
            "search_depth": search_depth
        }
        
        if include_domains:
            search_params["include_domains"] = include_domains
        if time_range:
            search_params["time_range"] = time_range
        
        results = tavily_client.search(**search_params)
        
        # Format results
        formatted_results = []
        for i, result in enumerate(results.get("results", []), 1):
            formatted_results.append(
                f"{i}. {result.get('title', 'No title')}\n"
                f"   URL: {result.get('url', 'No URL')}\n"
                f"   Content: {result.get('content', 'No content')[:300]}...\n"
                f"   Score: {result.get('score', 'N/A')}"
            )
        
        output = "\n\n".join(formatted_results)
        return [TextContent(type="text", text=output)]
    
    elif name == "tavily_extract":
        urls = arguments.get("urls", [])
        extract_depth = arguments.get("extract_depth", "advanced")
        
        if not urls:
            return [TextContent(type="text", text="Error: No URLs provided")]
        
        # Extract content
        results = tavily_client.extract(
            urls=urls,
            extract_depth=extract_depth
        )
        
        # Format extracted content
        formatted_content = []
        for result in results.get("results", []):
            url = result.get("url", "Unknown URL")
            content = result.get("raw_content", "No content extracted")
            
            formatted_content.append(
                f"URL: {url}\n"
                f"Content:\n{content[:2000]}..."  # Limit to first 2000 chars
            )
        
        output = "\n\n" + "="*80 + "\n\n".join(formatted_content)
        return [TextContent(type="text", text=output)]
    
    else:
        return [TextContent(type="text", text=f"Error: Unknown tool '{name}'")]


async def main():
    """Run the MCP server."""
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )


if __name__ == "__main__":
    asyncio.run(main())
