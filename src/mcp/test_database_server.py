"""Test the database MCP server."""

import asyncio

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def test_database_server() -> None:
    """Connect to the database server and test all its tools."""
    print("🔌 Connecting to database server...")

    server_params = StdioServerParameters(
        command="python",
        args=["-m", "src.mcp.database_server"],
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            print("\n📋 Database tools:")
            for tool in tools.tools:
                print(f"  - {tool.name}: {tool.description}")

            print("\n🔧 Getting sources...")
            result = await session.call_tool("get_sources", {})
            print(f"   {result.content[0].text[:200]}")

            print("\n🔧 Querying articles...")
            result = await session.call_tool("query_articles", {"limit": 5})
            print(f"   {result.content[0].text[:500]}")

            print("\n🔧 Searching for 'AI'...")
            result = await session.call_tool(
                "search_articles",
                {"query": "AI", "limit": 3},
            )
            print(f"   {result.content[0].text[:500]}")

            print("\n✅ Database MCP server working!")


if __name__ == "__main__":
    asyncio.run(test_database_server())
