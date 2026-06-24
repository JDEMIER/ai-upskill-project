"""Fetch articles from RSS feeds."""

import asyncio

import feedparser

from src.models.article import Article
from src.transformers.article_transformer import ArticleTransformer


class RSSFetcher:
    """Fetch raw RSS entries and delegate article transformation."""

    def __init__(
        self,
        feed_url: str,
        transformer: ArticleTransformer | None = None,
    ) -> None:
        """Initialize the RSS feed URL and transformer dependency."""
        self.feed_url = feed_url
        self.transformer = transformer or ArticleTransformer()

    async def fetch(self) -> list[Article]:
        """Fetch and transform articles from the RSS feed."""
        print(f"📰 Fetching from RSS: {self.feed_url}")

        # feedparser is synchronous, so it runs outside the event loop.
        feed = await asyncio.to_thread(feedparser.parse, self.feed_url)

        if getattr(feed, "bozo", False):
            print("⚠️ RSS feed reported a parsing warning: " f"{feed.bozo_exception}")

        articles: list[Article] = []

        for entry in feed.entries:
            article = self.transformer.transform_rss_entry(entry)

            if article is not None:
                articles.append(article)

        print(f"✅ Fetched {len(articles)} RSS articles")
        return articles


async def main() -> None:
    """Run a quick local RSS fetch demonstration."""
    fetcher = RSSFetcher("https://hnrss.org/frontpage")
    articles = await fetcher.fetch()

    print(f"\n📊 Fetched {len(articles)} RSS articles")
    for article in articles[:3]:
        print(f"  - {article.title[:70]}")


if __name__ == "__main__":
    asyncio.run(main())
