"""Tests for ArticleTransformer."""

from datetime import datetime

from src.transformers.article_transformer import ArticleTransformer


def test_transform_hackernews_item() -> None:
    """A valid Hacker News item should become an Article."""
    transformer = ArticleTransformer()

    item = {
        "title": "Test HN article",
        "url": "https://example.com/article",
        "time": 1_700_000_000,
        "text": "Example summary",
        "score": 42,
    }

    article = transformer.transform_hackernews_item(item)

    assert article is not None
    assert article.title == "Test HN article"
    assert article.url == "https://example.com/article"
    assert article.source == "hackernews"
    assert article.score == 42


def test_transform_hackernews_item_without_url_returns_none() -> None:
    """Posts without an external URL should be ignored."""
    transformer = ArticleTransformer()

    article = transformer.transform_hackernews_item(
        {
            "title": "Ask HN question",
            "time": 1_700_000_000,
        }
    )

    assert article is None


def test_transform_rss_entry() -> None:
    """A valid RSS entry should become an Article."""
    transformer = ArticleTransformer()

    entry = {
        "title": "RSS article",
        "link": "https://example.com/rss",
        "summary": "<p>Hello <strong>world</strong></p>",
        "published_parsed": (2026, 6, 24, 12, 0, 0, 0, 0, 0),
    }

    article = transformer.transform_rss_entry(entry)

    assert article is not None
    assert article.title == "RSS article"
    assert article.source == "rss"
    assert article.summary == "Hello world"
    assert article.published_at == datetime(2026, 6, 24, 12, 0)


def test_transform_rss_entry_without_url_returns_none() -> None:
    """RSS entries without links should be ignored."""
    transformer = ArticleTransformer()

    article = transformer.transform_rss_entry(
        {
            "title": "Missing link",
            "summary": "No URL available",
        }
    )

    assert article is None
