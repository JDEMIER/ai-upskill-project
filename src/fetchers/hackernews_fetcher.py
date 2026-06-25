"""Fetch top stories from HackerNews."""

import asyncio

import aiohttp

from src.fetchers.base_fetcher import BaseFetcher
from src.models.article import Article
from src.strategies.rate_limit_strategy import (
    RateLimitStrategy,
    SemaphoreStrategy,
)


class HackerNewsFetcher(BaseFetcher):
    """
    Fetch top stories from HackerNews.

    Inherits from BaseFetcher.
    Uses an injectable rate-limiting strategy.
    """

    BASE_URL = "https://hacker-news.firebaseio.com/v0"

    def __init__(
        self,
        transformer,
        storage,
        rate_limiter: RateLimitStrategy | None = None,
    ):
        super().__init__(transformer, storage)
        self.rate_limiter = rate_limiter or SemaphoreStrategy(10)

    async def _fetch_story(
        self,
        session: aiohttp.ClientSession,
        story_id: int,
    ) -> dict | None:
        """Fetch one HackerNews story safely."""
        item_url = f"{self.BASE_URL}/item/{story_id}.json"

        try:
            async with session.get(item_url) as response:
                response.raise_for_status()
                item = await response.json()
                return item if item else None
        except aiohttp.ClientError:
            return None

    async def fetch_articles(self) -> list[Article]:
        """Fetch top stories from HackerNews concurrently."""
        await self.rate_limiter.acquire()

        try:
            url = f"{self.BASE_URL}/topstories.json"

            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    response.raise_for_status()
                    story_ids = await response.json()

                tasks = [
                    self._fetch_story(session, story_id) for story_id in story_ids[:30]
                ]

                results = await asyncio.gather(*tasks)

            stories = [item for item in results if item is not None]
            return self.transformer.transform_hackernews(stories)

        except aiohttp.ClientError:
            return []

        finally:
            self.rate_limiter.release()

    def get_source_name(self) -> str:
        """Return source name."""
        return "hackernews"
