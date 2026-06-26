"""Database MCP server for querying the article database."""

import asyncio
import json
import sys

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

from src.database.db_manager import DatabaseManager


server = Server("database-server")
db_manager: DatabaseManager | None = None


async def init_db() -> None:
    """Initialize the database manager."""
    global db_manager

    db_manager = DatabaseManager()
    await db_manager.initialize()


@server.list_tools()
async def list_tools() -> list[Tool]:
    """List the database tools exposed by this MCP server."""
    return [
        Tool(
            name="query_articles",
            description="Query articles from the database with optional filters.",
            inputSchema={
                "type": "object",
                "properties": {
                    "source": {
                        "type": "string",
                        "description": (
                            "Optional source filter, such as 'hackernews' or 'rss'."
                        ),
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of articles to return.",
                        "default": 50,
                    },
                },
            },
        ),
        Tool(
            name="search_articles",
            description="Search article titles and summaries by keyword.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search keyword for titles and summaries.",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of results to return.",
                        "default": 20,
                    },
                },
                "required": ["query"],
            },
        ),
        Tool(
            name="get_sources",
            description="Return all article sources available in the database.",
            inputSchema={
                "type": "object",
                "properties": {},
            },
        ),
    ]


@server.call_tool()
async def call_tool(
    name: str,
    arguments: dict,
) -> list[TextContent]:
    """Execute a database tool request."""
    if db_manager is None:
        await init_db()

    assert db_manager is not None

    if name == "query_articles":
        articles = await db_manager.query_articles(
            source=arguments.get("source"),
            limit=arguments.get("limit", 50),
        )

        result = {
            "total": len(articles),
            "articles": articles[:10],
        }

    elif name == "search_articles":
        query = arguments["query"].lower()
        limit = arguments.get("limit", 20)

        all_articles = await db_manager.query_articles(limit=1000)

        matches = [
            article
            for article in all_articles
            if query in article["title"].lower()
            or query in (article.get("summary") or "").lower()
        ]

        result = {
            "total": len(matches),
            "query": query,
            "articles": matches[:limit],
        }

    elif name == "get_sources":
        articles = await db_manager.query_articles(limit=1000)
        sources = sorted({article["source"] for article in articles})

        result = {
            "sources": sources,
            "total": len(sources),
        }

    else:
        raise ValueError(f"Unknown tool: {name}")

    return [
        TextContent(
            type="text",
            text=json.dumps(result, indent=2),
        )
    ]


async def main() -> None:
    """Run the database MCP server over stdio."""
    await init_db()

    print("🗄️ Database MCP Server starting...", file=sys.stderr)
    print(
        "Tools: query_articles, search_articles, get_sources",
        file=sys.stderr,
    )

    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )


if __name__ == "__main__":
    asyncio.run(main())
