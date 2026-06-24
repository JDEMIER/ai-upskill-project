"""Tests for dependency injection in fetchers."""

from src.fetchers.hackernews_fetcher import HackerNewsFetcher
from src.fetchers.rss_fetcher import RSSFetcher
from src.transformers.article_transformer import ArticleTransformer
from src.utils.rate_limiter import RateLimiter


def test_hackernews_fetcher_accepts_injected_dependencies() -> None:
    """HackerNewsFetcher should keep provided dependencies."""
    transformer = ArticleTransformer()
    rate_limiter = RateLimiter(max_concurrent=3)

    fetcher = HackerNewsFetcher(
        transformer=transformer,
        rate_limiter=rate_limiter,
    )

    assert fetcher.transformer is transformer
    assert fetcher.rate_limiter is rate_limiter


def test_rss_fetcher_accepts_injected_transformer() -> None:
    """RSSFetcher should keep the transformer provided to it."""
    transformer = ArticleTransformer()

    fetcher = RSSFetcher(
        "https://hnrss.org/frontpage",
        transformer=transformer,
    )

    assert fetcher.transformer is transformer
