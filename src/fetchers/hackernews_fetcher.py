"""Fetch top stories from Hacker News."""

import asyncio

import aiohttp

from src.models.article import Article
from src.transformers.article_transformer import ArticleTransformer
from src.utils.rate_limiter import RateLimiter


class HackerNewsFetcher:
    """Fetch raw Hacker News data and delegate article transformation."""

    BASE_URL = "https://hacker-news.firebaseio.com/v0"

    def __init__(
        self,
        transformer: ArticleTransformer | None = None,
        rate_limiter: RateLimiter | None = None,
    ) -> None:
        """Initialize dependencies for fetching and transformation."""
        self.transformer = transformer or ArticleTransformer()
        self.rate_limiter = rate_limiter or RateLimiter(max_concurrent=10)

    async def fetch(self, limit: int = 30) -> list[Article]:
        """Fetch the top Hacker News stories."""
        print(f"📰 Fetching {limit} stories from HackerNews...")

        async with aiohttp.ClientSession() as session:
            story_ids = await self._fetch_top_story_ids(session)
            articles = await self._fetch_stories(session, story_ids[:limit])

        print(f"✅ Fetched {len(articles)} HackerNews stories")
        return articles

    async def _fetch_top_story_ids(
        self,
        session: aiohttp.ClientSession,
    ) -> list[int]:
        """Fetch IDs for the current top Hacker News stories."""
        url = f"{self.BASE_URL}/topstories.json"

        async with session.get(url) as response:
            response.raise_for_status()
            return await response.json()

    async def _fetch_stories(
        self,
        session: aiohttp.ClientSession,
        story_ids: list[int],
    ) -> list[Article]:
        """Fetch several stories concurrently."""
        tasks = [self._fetch_story(session, story_id) for story_id in story_ids]

        stories = await asyncio.gather(*tasks)

        return [story for story in stories if story is not None]

    async def _fetch_story(
        self,
        session: aiohttp.ClientSession,
        story_id: int,
    ) -> Article | None:
        """Fetch one raw HN item and delegate its transformation."""
        url = f"{self.BASE_URL}/item/{story_id}.json"

        try:
            async with self.rate_limiter:
                async with session.get(url) as response:
                    response.raise_for_status()
                    data = await response.json()

            return self.transformer.transform_hackernews_item(data)

        except aiohttp.ClientError as error:
            print(f"⚠️ Could not fetch story {story_id}: {error}")
            return None


async def main() -> None:
    """Run a quick local Hacker News fetch demonstration."""
    fetcher = HackerNewsFetcher()
    articles = await fetcher.fetch(limit=5)

    print("\n📊 Results:")
    for article in articles:
        print(f"  - {article.title[:70]}")


if __name__ == "__main__":
    asyncio.run(main())
