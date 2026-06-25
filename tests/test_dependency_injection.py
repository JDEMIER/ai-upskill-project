"""Tests for dependency injection in fetchers."""

from src.fetchers.hackernews_fetcher import HackerNewsFetcher
from src.fetchers.rss_fetcher import RSSFetcher
from src.storage.markdown_storage import MarkdownStorage
from src.transformers.article_transformer import ArticleTransformer


def test_hackernews_fetcher_accepts_injected_dependencies() -> None:
    """HackerNewsFetcher should keep provided dependencies."""
    transformer = ArticleTransformer()
    storage = MarkdownStorage("data/test")

    fetcher = HackerNewsFetcher(transformer, storage)

    assert fetcher.transformer is transformer
    assert fetcher.storage is storage


def test_rss_fetcher_accepts_injected_dependencies() -> None:
    """RSSFetcher should keep provided dependencies."""
    transformer = ArticleTransformer()
    storage = MarkdownStorage("data/test")

    fetcher = RSSFetcher(
        "https://hnrss.org/frontpage",
        transformer,
        storage,
    )

    assert fetcher.transformer is transformer
    assert fetcher.storage is storage
