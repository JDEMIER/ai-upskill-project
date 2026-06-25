"""Integration tests for article fetchers."""

import asyncio
import time

import pytest

from src.fetchers.hackernews_fetcher import HackerNewsFetcher
from src.fetchers.rss_fetcher import RSSFetcher
from src.storage.markdown_storage import MarkdownStorage
from src.transformers.article_transformer import ArticleTransformer


@pytest.mark.asyncio
async def test_both_fetchers():
    """Test both fetchers work."""
    transformer = ArticleTransformer()
    storage = MarkdownStorage("data/test")

    hn = HackerNewsFetcher(transformer, storage)
    rss = RSSFetcher(
        "https://hnrss.org/frontpage",
        transformer,
        storage,
    )

    hn_articles = await hn.fetch_articles()
    rss_articles = await rss.fetch_articles()

    assert isinstance(hn_articles, list)
    assert isinstance(rss_articles, list)
    assert len(hn_articles) > 0
    assert len(rss_articles) > 0


@pytest.mark.asyncio
async def test_concurrent_fetching():
    """Test fetching from both sources concurrently."""
    transformer = ArticleTransformer()
    storage = MarkdownStorage("data/test")

    hn = HackerNewsFetcher(transformer, storage)
    rss = RSSFetcher(
        "https://hnrss.org/frontpage",
        transformer,
        storage,
    )

    start = time.time()

    hn_articles, rss_articles = await asyncio.gather(
        hn.fetch_articles(),
        rss.fetch_articles(),
    )

    elapsed = time.time() - start

    assert isinstance(hn_articles, list)
    assert isinstance(rss_articles, list)
    assert len(hn_articles) > 0
    assert len(rss_articles) > 0

    print(
        f"⚡ Fetched {len(hn_articles)} HackerNews and "
        f"{len(rss_articles)} RSS articles in {elapsed:.2f}s"
    )
