"""Reusable article-search skill backed by the MCP database server."""

import asyncio
import json
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class SearchSkill:
    """
    Reusable skill for searching articles.

    This class provides a higher-level interface over the
    `search_articles` MCP database tool.
    """

    def __init__(self) -> None:
        self.server_params = StdioServerParameters(
            command="python",
            args=["-m", "src.mcp.database_server"],
        )

    async def search(
        self,
        query: str,
        limit: int = 10,
    ) -> dict[str, Any]:
        """Search stored articles by keyword."""
        print(f"🔍 SearchSkill: Searching for '{query}'...")

        try:
            async with stdio_client(self.server_params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()

                    result = await session.call_tool(
                        "search_articles",
                        {
                            "query": query,
                            "limit": limit,
                        },
                    )

                    data = json.loads(result.content[0].text)

                    print(f"   Found {data['total']} matches")

                    return {
                        "success": True,
                        "query": query,
                        "total": data["total"],
                        "articles": data["articles"],
                    }

        except Exception as error:
            print(f"   ❌ Search failed: {error}")

            return {
                "success": False,
                "query": query,
                "error": str(error),
                "articles": [],
            }


async def test_search_skill() -> None:
    """Run a local SearchSkill demonstration."""
    skill = SearchSkill()
    result = await skill.search("machine learning", limit=5)

    print("\n✅ SearchSkill tested")
    print(f"   Success: {result['success']}")
    print(f"   Total: {result.get('total', 0)}")
    print(f"   Articles: {len(result['articles'])}")

    if result["articles"]:
        print("\n   First result:")
        print(f"   - {result['articles'][0]['title']}")


if __name__ == "__main__":
    asyncio.run(test_search_skill())
